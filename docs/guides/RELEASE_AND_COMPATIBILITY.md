# 发布与兼容说明

## 版本状态

- 当前包版本：`0.3.1`（已发布到 PyPI）。
- 版本号不会因为后续硬化任务自动提升；是否发布 `1.0.0` 由 T19 和用户决定。
- 版本号唯一来源是 `src/ares_tools/__init__.py` 的 `__version__`；`--version` 同时报告包版本
  和 ARES 报告 schema。

## 0.3.1 主要变化

- 新增可写的 `AresInput` Python API，支持从 init/derived/PAO 性质模板或现有文件构造输入；
  支持按路径修改参数、追加列表/表数组条目、自动建块，并在写出前做本地检查。
- 对齐 ARES2026 当前 PAO 阶段规则：`pao_sparse`、`pao_hrs_full_fft`、模型变换和
  standalone post-processing 判定；补齐相关任务文档。
- `nscf` 接受全部 k 点模式；`bands` 保留 line/explicit 限制；其他固定势任务的 line
  模式只给 warning。
- 生成 TOML 时，双层数组逐项换行；`config init` 和 `nscf` 派生输出使用字段注释，光学
  输入补全 `OMEGAMAX`/`NEDOS`/`CSHIFT` 及基础字段注释。
- `config init` 默认输出改为 `<task>.toml`（SCF 为 `scf.toml`），菜单默认同步；显式 `-o`
  行为不变。
- 自动高对称路径的断开段/PBC 说明改为 note，不再触发 warning HINT 或把确认默认改为
  `[y/N]`。
- 补齐 Python classifiers；PyPI 元数据中的 Python 版本徽章会在本版本修复。

### 兼容性提示

- `config init` 省略 `-o` 时的默认文件从 `ares.toml` 改为 `<task>.toml`；依赖旧默认名的
  脚本请显式传 `-o ares.toml`。
- `config check` 和 `inspect` 的默认配置文件仍为 `ares.toml`；使用其他文件名时显式传入。
- 现有 CLI 子命令、参数语义、退出码、报告/数据 schema、列名和单位保持不变。

## 0.3.0 主要变化

- 新增独立的 `nscf` 输入生成入口，覆盖 `nscf`/`bands`/`dos`/`pdos`/`optics`；
  `config derive` 的命令行和菜单入口移除，旧命令改用 `arestools nscf --from ...`。
- k 点和 optics 都支持直接生成；`--kpoints FILE`、`--optics-file` 仍作为补充片段入口。
- 新增 PAO 三阶段 `pao projection`、`pao uv`、`pao properties` 和独立 `ares-pao`
  性质输入；`pao properties` 菜单支持按功能设置参数，并在未显式设置时写入 ARES 默认值。
- 交互菜单增加生成前确认、warning 预检、字段状态颜色、长诊断换行对齐，以及直接 k 点设置。
- `config init`、`config check`、`config apply`、结构编辑、结果提取和绘图入口保留；
  PAO 这部分只生成输入，计算由外部程序完成。

## 运行环境

- Python：最低 3.11；CI 验证 3.11、3.12、3.13（Ubuntu）。
- 运行时依赖：`numpy`、`toml`、`ase>=3.24`、`matplotlib`；ASE 会带入 SciPy。
- 开发依赖：`pytest`、`ruff`、`build`、`twine`。
- 运行时没有可选依赖分组，也没有全局用户配置文件。

## ARES 格式兼容

| 输入/输出 | 当前兼容范围 | 不兼容时行为 |
| --- | --- | --- |
| ARES TOML 输入 | 大写官方名称、规范小写名称；枚举词或数字；布尔 `true`/`false` 或 `1`/`0` | 未知名称/类型/枚举报错；未知字段保留并警告 |
| 运行报告 `<prefix>.json` | schema 1；必需字段/产物清单/状态/收敛字段 | 缺少必需字段或不支持 schema 明确失败 |
| `.eigen.dat` | schema 1；支持 `unavailable` 明确标记 | 缺列/坏行/不支持 schema 失败 |
| `.bands.dat` | schema 1（标量）和 schema 2（共线自旋） | 缺列/坏行/不支持 schema 失败 |
| `.dos.dat`/`.pdos.dat` | schema 1；标量/自旋、通道标签和 `unavailable` | 缺列/坏行/不支持 schema 失败 |
| `.optics.dat` | T07 用户跳过，当前不提供解析/导出兼容承诺 | 不提供解析器 |

单位按文件里的声明保留；需要 eV/Ha 双列时只作为显式导出列，不做自动换算。报告和产物的
路径来自报告的 `artifacts` 和显式输入，不靠扫描目录猜测。

## 变更与弃用

- 公开 CLI 选项、退出码、JSON/CSV/TSV schema、列名和单位属于兼容契约。
- Python 包顶层稳定导出包括 `main`、`AresInput`、结构读写/编辑、配置构建/检查
  （`build_init_config`、`build_derived_config`、`build_pao_config`、`check_config`）、
  `inspect_run` 和 `__version__`；内部模块不承诺稳定。
- 遇到不支持的格式或 schema 会直接报错，不会悄悄退回 legacy 模式。以后如果加 legacy 模式，
  需要显式开启，并附迁移说明。
- 破坏性接口变化先在设计和开放问题中记录，再提供迁移说明和版本说明。
- 配置文本合并保留未触及内容；新功能不改变既有 k 点/配置字段语义。
- 还没做的功能会在 README 和使用指南里标明，例如光学提取/绘图和 Wannier。PAO 输入生成由
  T23/T24 支持；实际计算和结果解析由外部程序负责。

## 发布检查

T18/T19 执行并在任务记录中保存：

1. 版本号和 `__version__`/元数据一致；
2. 全量 pytest、`ruff check .`、`ruff format --check .`；
3. `python -m build`、`twine check`；
4. 临时干净环境安装 wheel/sdist 并运行 `arestools --version`；
5. 先 TestPyPI，再正式 PyPI；未经用户明确确认不执行上传、tag 或 push。
