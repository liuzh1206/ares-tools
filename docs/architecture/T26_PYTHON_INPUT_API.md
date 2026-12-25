# T26-PYTHON_INPUT_API 设计

- 状态：已完成（R1）
- 任务：`T26-PYTHON_INPUT_API`
- 依据：用户要求“用 Python 脚本改输入的所有参数，不只限交互模板”；现有
  `build_init_config`、`build_derived_config`、`generate_pao_config` 和 ARES 词表
- 范围：新增可写的 `AresInput` 对象、模板构造入口、自动补块、ARES 名称/枚举规范化和
  写出检查；新增面向脚本的开发者文档，并审查用户教程
- 非目标：不运行 ARES、不做完整的 ARES 科学校验、不替代 CLI、不改变现有模板生成语义

## 1. 目标

用户拿到一个 ARES 输入模板后，应当只写 Python 就能继续修改任意 ARES 输入参数：

```python
from ares_tools import AresInput

cfg = AresInput.from_init(
    task="scf",
    structure_path="ares.cell",
    output_path="ares.toml",
    kpoints_fragment={"mode": "automatic", "grid": [4, 4, 4]},
)
cfg.set("SYS.ECUT", 60.0)
cfg.set("SYS.DIPOLE.AXIS", "z")
cfg.set("CTRL.STATS.TIMING", "detailed")
cfg.write("ares.toml", force=True)
```

如果参数所在的块在模板里不存在，`set` 自动创建该块；如果用户写了 ARES 官方大写名称或
规范小写名称、枚举词或数字、`true/false` 或 `1/0`，写出时统一变成 ARES 大写名称、数字
枚举和 `true/false`。

## 2. 公开 API

新模块 `ares/input.py`，包顶层导出 `AresInput`。

### 2.1 构造

| 入口 | 用途 |
| --- | --- |
| `AresInput.from_document(document)` | 包装已生成或已读入的 ARES 字典；`build_init_config` 等返回的字典可直接传入 |
| `AresInput.load(path)` | 读取现有 `ares.toml` |
| `AresInput.from_init(**options)` | 调用 `build_init_config` 得到模板，不直接写文件 |
| `AresInput.from_derived(**options)` | 调用 `build_derived_config` 得到模板，不直接写文件；生成提示保存在 `notices` |
| `AresInput.from_pao_properties(**options)` | 调用 `build_pao_config` 得到独立 `ares-pao` 性质模板，不直接写文件 |

`from_init`、`from_derived`、`from_pao_properties` 本质上是给现有 builder 加一层对象
包装；模板本身的选项、校验和路径规则不变。

### 2.2 参数读写

- `set(path, value)`：设置或替换任意参数；中间不存在的表会自动创建。
- `get(path, default=None)`：读取规范化后的值；缺失时返回 `default`。
- `append(path, item)`：向列表字段追加一项，用于 `SPEC`、Hubbard 条目和数组字段。
- `remove(path)`：删除参数，不自动重排列表或改写其他字段。
- `unknown_fields()`：返回当前文档里词表不认识的字段路径。
- `notices`：模板构造时返回的提示，例如派生输入的 warning。

`get` 返回规范化内部值（如 `"scf"`、`"automatic"`、`True`）；写出的 TOML 仍使用数字枚举
和 `true/false`。

### 2.3 序列化与检查

- `to_dict()`：返回规范化内部模型（规范小写名和枚举词）的副本。
- `to_ares_dict()`：返回 ARES 写出形式（大写名称、数字枚举）的副本。
- `render()`：返回 ARES TOML 文本。
- `validate()`：调用本地 `config check` 对内存文档做检查，返回 `ConfigCheckReport`。
- `write(path, *, force=False, validate=True)`：原子写文件；默认先做本地检查，存在 error 时
  不写文件。`validate=False` 可显式跳过本地检查。

## 3. 路径与值规则

路径使用 ARES 块/键名，点号分隔；表数组用 `[index]`：

```python
cfg.set("CTRL.PREFIX", "si")
cfg.set("SYS.DIPOLE.AXIS", "z")
cfg.set("SPEC[0].PSEUDO", "Si.upf")
cfg.append("SPEC", {"LABEL": "O", "PSEUDO": "O.upf"})
```

- 每一段接受 ARES 官方大写名称（如 `SYS`、`CTRL`、`SPEC`）或规范小写名称（如
  `system`、`control`、`species`）。不接受其他大小写或历史拼写。
- 值接受现有词表支持的形式：枚举词或数字编号、布尔值或 `1/0`。
- 每次修改后在完整文档上重新规范化，因此 `input_dft`/`xc_backend` 这类跨字段规则也按
  整份文档检查。
- `set` 只接受当前词表里的 ARES 名称；未知名称直接报错，避免拼错参数。已从文件读入的
  未知字段原样保留，`unknown_fields()` 和 `validate()` 会报告。
- 中间表不存在时自动创建。表数组（如 `SPEC`）不会因为 `SPEC[1]` 越界而自动补空条目；先用
  `append` 添加条目，再按索引修改。
- 也接受由名称和整数组成的序列作为路径，例如
  `cfg.set(("SPEC", 0, "PSEUDO"), "Si.upf")`。

## 4. 模板与路径

- `from_init`/`from_derived`/`from_pao_properties` 不写文件；模板里的相对路径仍按传入
  builder 的 `output_path` 计算。用户应把最终输出路径传给构造入口，或随后显式修改路径字段。
- 现有的 `build_init_config`、`build_derived_config`、`build_pao_config` 继续返回字典；
  `AresInput.from_document` 可包装任何已有字典。
- `generate_pao_config` 的原有 CLI 行为和返回类型保持不变；新增 `build_pao_config` 供对象
  构造使用。

## 5. 写出保证与边界

- `render`/`write` 统一使用现有词表输出大写名称、数字枚举和 `true/false`；不产生需要手工
  修正大小写、补块或补枚举编号的输入。
- 本地检查只覆盖现有 `config check` 能判断的内容；最终是否可运行仍以 ARES 自身检查为准。
- 模板已有的来源/任务约束、PAO 阶段约束和路径覆盖保护继续由原 builder 负责。
- 用户修改后新增的参数如果不满足 ARES 的科学输入要求，属用户输入；接口保证名称、枚举、
  块结构和 TOML 写出正确。

## 6. 文档

- 新增 `docs/guides/PYTHON_API.md`，按脚本使用场景写成使用说明，包含构造、参数读写、自动
  建块、数组、检查和写出示例。
- README 增加“开发者文档”入口，链接到 `DEVELOPMENT.md` 和 Python 输入 API 指南。
- 审查 README、PyPI 说明、USAGE 和开发相关教程，去掉只讲实现细节的段落，改成用户能照做
  的步骤。
- 更新源码架构、项目设计和文档索引，记录新模块和公开入口。

## 7. 测试与验收

- `tests/test_python_input.py`：路径解析、块自动创建、枚举/布尔规范化、整文档跨字段规则、数组、
  索引、删除、未知字段、错误路径、模板构造、写回和本地检查。
- `tests/test_package.py`：同步顶层导出和模块列表。
- 现有全量测试、ruff check 和 ruff format --check 通过。
- 文档检查：示例与实现一致，README/PyPI/USAGE 的入口可用。
