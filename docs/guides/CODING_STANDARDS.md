# Python 代码规范

- 状态：生效（2026-12-24）
- 适用：`src/ares_tools/`、`tests/` 以及仓库内 Python 工具脚本
- 依据：Python 官方文档与 PEP、Python Packaging User Guide、NumPy 文档风格和 pytest 实践；
  与本项目设计冲突时，以设计/架构和 `DEVELOPMENT.md` 的约束为准。

## 1. 原则与自动检查

1. 可读性优先于技巧。遵循 PEP 20 的“明确优于隐晦、简单优于复杂、可读性重要”。
2. 对外行为（CLI、TOML、数据文件、退出码）由设计和架构定义；代码结构服从模块边界。
3. 用工具固定机械规则：

   ```bash
   ruff format --check .
   ruff check .
   python -m pytest
   ```

   `pyproject.toml` 是工具配置的唯一来源。当前行宽为 100，目标版本与 `requires-python`
   一致，使用 Ruff 的 `E`、`F`、`I`、`UP`、`B` 规则集；`ares_tools` 为第一方导入。

4. 不靠注释或口头约定代替可执行的检查；新增例外必须在变更说明中写明原因。

参考：

- [PEP 8 – Style Guide for Python Code](https://peps.python.org/pep-0008/)
- [PEP 20 – The Zen of Python](https://peps.python.org/pep-0020/)
- [Ruff formatter](https://docs.astral.sh/ruff/formatter/) 与 [Ruff rules](https://docs.astral.sh/ruff/rules/)

## 2. 格式与命名

- 使用 Ruff 格式化，不手工调整对齐、空行和引号风格；文件使用 UTF-8、LF 换行、末尾保留
  换行。
- 导入顺序为标准库、第三方、第一方；使用绝对导入，不做 `from x import *`。导入仅用于真实
  依赖，局部导入用于 ASE、matplotlib 等重依赖或避免不必要启动开销。
- 命名遵循 PEP 8：模块/函数/变量 `snake_case`，类 `PascalCase`，常量
  `UPPER_SNAKE_CASE`，私有实现前缀 `_`。文件名和 CLI 参数使用英文；避免与内置名同名。
- 单个函数保持短小，一个函数只做一件可命名的事；复杂条件提取为带名字的辅助函数或布尔
  变量。重复三次以上的规则才提取公共函数，避免为未来猜测建立抽象。
- 字面量优先使用 f-string；数值格式化使用确定的格式（如 `.16e`），不依赖 locale。
- 默认参数不可使用可变对象；需要默认空集合时用 `None` 并显式创建。
- 一行只做一件事；早期返回减少嵌套。删除未被调用的代码，不保留注释掉的旧实现。

参考：

- [PEP 8 – Naming conventions](https://peps.python.org/pep-0008/#naming-conventions)
- [Python 教程：模块](https://docs.python.org/3/tutorial/modules.html)

## 3. 类型与公共接口

- 所有公开模块、类和函数写类型注解；在模块顶部使用 `from __future__ import annotations`
  以统一延迟注解和前向引用写法。集合类型优先用 `list`、`dict`、`tuple` 和
  `collections.abc`。
- 不用 `Any` 逃避建模；输入、输出和错误条件能表达时用明确类型、`Literal`、数据类或
  `Protocol`。不追求给每个局部变量加注解。
- 公共数据模型用 `@dataclass`；解析结果和值对象在可行时 `frozen=True`。科学量字段名必须
  带单位后缀，例如 `energy_ha`、`energy_ev`、`weight_bohr`。
- 内部语义使用内部枚举或字符串常量；ARES 的数字枚举编号只存在于 `ares/vocabulary.py`/序列化边界，
  不扩散到领域 API。ARES 的 1-based 索引和自旋编号在数据模型中保留其原始语义，转换只发生在
  明确的导出/绘图边界。
- 包顶层 `__init__.py` 只暴露版本和有意支持的稳定名称；内部模块可被测试和同包代码导入，
  但不自动构成公共 API。不要为了测试暴露生产代码不需要的钩子。
- 公开函数不读取全局可变状态，不输出到 stdout；参数和返回值使用显式对象。I/O、筛选和
  格式化分层，避免一个函数同时解析、修正物理量并写图。

参考：

- [PEP 484 – Type Hints](https://peps.python.org/pep-0484/)
- [PEP 526 – Syntax for Variable Annotations](https://peps.python.org/pep-0526/)
- [PEP 561 – Distributing and Packaging Type Information](https://peps.python.org/pep-0561/)
- [typing 文档](https://docs.python.org/3/library/typing.html) 与
  [dataclasses 文档](https://docs.python.org/3/library/dataclasses.html)

## 4. 错误处理与消息

- 可预期的失败使用 `core/errors.py` 中的异常层级；模块抛出的异常不应依赖 CLI 才知道如何解释。
  CLI 在边界把异常映射为设计规定的退出码，不捕获后静默继续。
- 不用裸 `except`，不用异常做正常控制流；捕获后保留原因（`raise ... from err`）或把它转成
  带上下文的项目异常。
- 错误消息必须可操作：包含文件/字段/任务、期望与得到的内容，以及可执行的修复方向。禁止只
  写 `failed`、`invalid input` 之类无法定位的消息。
- 校验放在边界：TOML 读取、结构读取、报告/数据文件解析和显式参数处检查；内部模块可以
  信任已经验证的不变量，但仍应对会破坏内存/文件写入的数据做防御检查。
- 对“缺失”“不支持”和有歧义的输入明确失败，不猜默认值、不静默回退。多候选时先按契约排序，
  再明确报错或使用用户显式指定的来源。
- 警告使用明确输出（CLI 的 stderr）或 `warnings.warn`，并在测试中验证可见性；不得因为
  警告而继续产生看似完整的结果。

参考：

- [Python 教程：错误和异常](https://docs.python.org/3/tutorial/errors.html)
- [Python 日志和 warnings 文档](https://docs.python.org/3/library/warnings.html)

## 5. 文件、路径与数据读写

- 内部路径参数优先接受 `pathlib.Path`（或 `os.PathLike`），在边界转换；相对路径的基准必须
  显式，不依赖进程当前目录的隐式状态。
- 打开文本文件显式指定 `encoding="utf-8"`；不要依赖平台默认编码。大文件逐行读取，避免把
  整个数据文件读入内存。
- 配置和数据写入使用同目录临时文件、刷写/关闭后原子替换；默认拒绝覆盖已有数据文件和配置。
  覆盖需要显式的 `--force`/`--replace` 语义。配置修改前创建不覆盖的备份。
- 库模块不向 stdout 打印数据或诊断；CLI 负责把数据写 stdout、把诊断写 stderr。数据写
  `--output -` 时保证 stdout 不含诊断。文件写入失败不得留下半成品目标文件。
- TOML 通过 `toml` 解析，名称转换和枚举处理必须经过 `ares/vocabulary.py`；不得在调用方硬编码 ARES
  块名、键名、数字编号或字符串值。不得规范化路径、标签和前缀等字符串值。
- 解析 ARES 数据文件必须先核对文件头/schema/列数；导出必须保留原始精度，坏行或字段数不一致
  时失败，不跳过坏行继续输出。
- 数据文件的列元数据包含单位；仅在显式导出列时换算，不在解析或绘图时偷偷换算。
- 写临时文件和备份的命名要稳定且不覆盖其他进程文件；遇到锁、权限或并发冲突给退出码 5 和
  修复建议。

参考：

- [pathlib 文档](https://docs.python.org/3/library/pathlib.html)
- [tempfile 文档](https://docs.python.org/3/library/tempfile.html)
- [os.replace 文档](https://docs.python.org/3/library/os.html#os.replace)
- Python Packaging User Guide：[Writing your pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)

## 6. 文档字符串与注释

- 每个模块写模块 docstring，说明职责和不负责的内容；公开类/函数写 docstring，包含用途、
  参数、返回值、抛出的异常和单位约定。遵循 PEP 257 的摘要行、空行和缩进规则；公开科学 API
  的参数/返回值使用 NumPy 文档风格的 `Parameters`、`Returns`、`Raises`、`Notes` 段。
- 内部函数可以只写一句目的，但复杂筛选、单位换算和格式判断必须说明依据。
- 注释解释“为什么”，不重复代码字面意思；引用 ARES 输入/输出规范、格式约定或外部算法时写依据
  和版本，不写无法核对的“以前”“旧逻辑”。
- `TODO`/`FIXME` 必须关联任务名或问题 ID；任务关闭时清理或转移。
- 文档和 docstring 默认中文；标识符、文件名、CLI 参数、TOML 键和 Git 主题使用英文。公开 API
  改变时同步更新 docstring、`docs/` 和任务测试记录。

参考：

- [PEP 257 – Docstring Conventions](https://peps.python.org/pep-0257/)
- [NumPy 文档风格指南](https://numpydoc.readthedocs.io/en/latest/format.html)
- [Python 教程：文档字符串](https://docs.python.org/3/tutorial/controlflow.html#documentation-strings)

## 7. CLI 约定

- 使用标准库 `argparse` 和子命令；每个子命令只把参数转换为业务模块调用，不在 parser 回调里
  写文件或做科学计算。命令名和“功能 → 子命令”的映射按设计保持稳定。
- 有子命令时严格非交互；只有显式菜单入口在 TTY 中交互。无参数的非 TTY 调用打印帮助并以
  用法错误退出，绝不等待 stdin。
- 数据输出到 stdout 或 `--output -`；日志、警告和进度写 stderr。解析失败返回非零退出码，
  并在 stderr 给出下一步。
- 参数默认值、枚举/字面量的接受范围与设计/架构一致；不要把用户说的 ARES 词和工具 CLI 的
  枚举混为一谈。CLI 可以接受便于人的词，但写出 ARES TOML 时由 `ares/vocabulary.py` 转成数字编号。
- CLI 帮助、错误、`Hint:` 和菜单文本使用英文，项目文档保持中文；这样避免非 UTF-8 输出
  环境的编码问题，也便于跨平台使用。退出码和结构化输出是机器可读契约。
- 帮助文本写明单位、默认值、限制和示例；`--help`、`--version` 不触发写文件。
- 可选的交互菜单只调用与命令行相同的函数并打印等价命令；测试不得依赖 TTY 交互。
- 带设置项的菜单操作使用状态化表单：`Current settings` 常驻显示，设置项可反复修改，草稿在
  菜单会话内保留；命令失败时留在当前表单并保留设置，成功后才退出。Help/Version 等无设置
  项的动作可以不使用表单。新增菜单功能按此模式实现。
- 菜单提示中的缩写先解释含义再给例子；长说明按逻辑拆成多行，避免把多个选项和示例塞在
  一行。例如 PBC 要说明 1/0 和 3D/2D/1D 例子，Path source 的 text/file/auto 分行说明。

参考：

- [argparse 文档](https://docs.python.org/3/library/argparse.html)
- Python 官方教程：[Command Line Arguments](https://docs.python.org/3/tutorial/stdlib.html#command-line-arguments)

## 8. 依赖与导入

- 只用 `pyproject.toml` 声明的运行时依赖：`numpy`、`toml`、`ase`、`matplotlib`；没有运行时
  extra；开发依赖是 `pytest`、`ruff`。新增依赖前先更新设计和架构。
- 不直接导入 `spglib`；`ase` 只在自动 k 路径分支局部导入，`matplotlib` 只在绘图入口局部
  导入。两者是基础依赖，缺失时不通过 `OptionalDependencyError` 或退出码 6 表示。
- 优先标准库；不为小功能引入 pandas、pymatgen、Rust/PyO3 或同类框架。
- 避免模块导入时做文件 I/O、网络请求或注册全局状态；导入应可在无显示环境下完成。

## 9. 测试代码规范

- 使用 pytest；文件 `test_<subject>.py`，测试名描述行为，如
  `test_derive_preserves_source_scientific_fields`。测试公共行为和契约，不绑定私有实现。
- 测试结构遵循 Arrange–Act–Assert；使用 `tmp_path`、`capsys`、`monkeypatch` 和
  `pytest.raises(..., match=...)`；不依赖当前目录、网络、真实 ARES 可执行文件、时间或随机数
  的未固定状态。
- 数值比较使用明确容差（`pytest.approx` 或 `numpy.testing.assert_allclose`）并写清单
  `atol`/`rtol`；误差来自真实 ARES fixture 时在测试记录中注明。不要用整文件字符串比较代替
  对关键字段/差异的检查，除非格式本身就是契约。
- 真实 ARES 输出夹具放在 `tests/fixtures/`，记录夹具来源、输入、单位、提取命令和
  必要的校验和；不提交受限 VASP 数据、波函数或超大二进制。
- CLI 测试覆盖：非 TTY 不等待输入、`--output -` 的 stdout 纯净、诊断在 stderr、退出码、
  `--json`/`--format` 结构；配置测试覆盖备份、原子替换、拒绝覆盖和 `--replace`；k 点测试
  覆盖手动路径、ASE 1D/2D/3D 自动路径、`--pbc`、reduced 模式和分段警告可见性；绘图测试
  直接运行 smoke test，不依赖 optional extra。
- 测试先行是推荐做法，但不能为了测试增加公开 API、放宽断言或改变生产设计。删除/跳过测试
  或放宽阈值必须在任务记录中说明理由。

参考：

- [pytest 文档](https://docs.pytest.org/en/stable/)
- [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) 与
  [tmp_path](https://docs.pytest.org/en/stable/how-to/tmp_path.html)
- [Python 官方 unittest 文档](https://docs.python.org/3/library/unittest.html)（标准库边界与
  `unittest.mock` 约定可参考）

## 10. 性能、可靠性与安全

- 先把正确性、错误信息和可复现性做好，再优化；优化必须有可重复的测量，不凭猜测改动格式或
  精度。优先用 NumPy 向量化处理数组，避免在 Python 循环中处理大规模数据。
- 保持确定性：固定 section/列顺序、稳定排序、显式浮点格式、无隐式全局配置。不要在库代码中
  改变 `matplotlib` 全局后端；只在绘图入口选择 `Agg`/用户请求的后端。
- 不运行求解器，不提交作业，不实现设计第 2.2 节明确排除的物理功能；不把 `.log` 当科学
  数据源，不读取 `aresbin`、WFC 或 PAO 数据。
- 不使用 `eval`/`exec`、不受控的动态导入、`pickle` 或 `shell=True` 处理外部数据；不对用户
  路径做无校验的删除/覆盖。不记录凭据、秘密环境变量或受限源码/数据。
- 读取外部文件时限制依赖的格式/版本；错误路径必须保持原文件不变，这是数据可靠性的组成
  部分。

## 11. 修改检查清单

提交前逐项确认：

- [ ] 改动位于正确的模块，未越过 `DEVELOPMENT.md` 的职责边界。
- [ ] 公开 API/CLI/TOML/导出契约变化已更新设计/架构和任务文档。
- [ ] ARES 名称/枚举只通过 `ares/vocabulary.py` 读写；新名称/编号有来源记录。
- [ ] 新路径有正常路径和失败路径测试；测试断言没有被削弱或跳过。
- [ ] 没有静默覆盖、猜文件名、解析 `.log` 获取科学数据或吞异常。
- [ ] `ruff format --check .`、`ruff check .`、`python -m pytest` 通过，或未运行项在任务
      记录中说明原因。

## 12. 参考项目与文档

以下项目/文档只作为实践参考，具体约定以本仓库设计和架构为准：

| 来源 | 本项目采用的实践 |
| --- | --- |
| [Python 官方教程](https://docs.python.org/3/tutorial/) 与 [标准库文档](https://docs.python.org/3/library/) | 标准库优先、`pathlib`、`argparse`、异常链、明确编码 |
| [PEP 8](https://peps.python.org/pep-0008/) / [PEP 257](https://peps.python.org/pep-0257/) | 命名、导入、docstring 结构 |
| [PEP 484](https://peps.python.org/pep-0484/) / [PEP 526](https://peps.python.org/pep-0526/) / [PEP 561](https://peps.python.org/pep-0561/) | 公开 API 类型注解和类型标记 |
| [PEP 621](https://peps.python.org/pep-0621/) / [PEP 440](https://peps.python.org/pep-0440/) / Python Packaging User Guide | `pyproject.toml` 元数据、`src` 布局、版本号 |
| [Python Packaging User Guide – src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) | 防止构建/导入混淆的包布局 |
| [Ruff](https://docs.astral.sh/ruff/) | 格式化和 lint 的单一工具入口 |
| [pytest](https://docs.pytest.org/en/stable/) | fixture、参数化、临时目录、异常断言 |
| [NumPy 文档风格](https://numpydoc.readthedocs.io/en/latest/format.html) | 科学 API 的 docstring 与单位说明 |
| [Requests 发布历史](https://requests.readthedocs.io/en/latest/community/updates/) / [pytest 向后兼容政策](https://pytest.org/en/stable/backwards-compatibility.html) | 向后兼容、弃用提示、公开 API 与内部实现分离 |
| [Python 3.11 文档：类型提示](https://docs.python.org/3/library/typing.html) / [importlib.metadata](https://docs.python.org/3/library/importlib.metadata.html) | 最低版本兼容和包版本读取 |
