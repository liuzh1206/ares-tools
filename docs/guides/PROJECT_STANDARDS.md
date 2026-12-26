# 项目规范

- 状态：生效（2026-12-24）
- 适用：`ares-tools` 包的源码、测试、文档、依赖、版本和发布。
- 相关文档：[设计](../architecture/ARES_TOOLS_DESIGN.md)、
  [软件架构](../architecture/SOFTWARE_ARCHITECTURE.md)、[代码规范](CODING_STANDARDS.md)、
  [开发流程](../AI_END_TO_END_WORKFLOW.md)、[开发环境](../../DEVELOPMENT.md)。

## 1. 单一事实来源

| 信息 | 唯一来源 |
| --- | --- |
| 对外行为、范围、CLI 语义 | [设计方案](../architecture/ARES_TOOLS_DESIGN.md) 和已确认的开放问题 |
| 模块边界、数据流和关键决策 | [软件架构](../architecture/SOFTWARE_ARCHITECTURE.md) |
| 包元数据、依赖、脚本、工具配置 | `pyproject.toml` |
| 版本号 | `src/ares_tools/__init__.py` 的 `__version__`（打包时动态读取） |
| ARES 输入名称和枚举编号 | `ares/vocabulary.py` 中冻结的 ARES 表及其来源记录；不能在各模块另写一份 |
| 任务范围、进度、验收证据 | `docs/implementation-notes`、`docs/testing`、`docs/open-questions` 的三件套 |
| 开发命令和环境 | `DEVELOPMENT.md` |
| 协作和提交流程 | `AGENTS.md` 与 [开发流程](../AI_END_TO_END_WORKFLOW.md) |

发现两处说法不一致时，先确认改动意图，再更新单一事实来源和引用它的文档；不要在新代码里
悄悄选择其中一种。

## 2. 仓库和包结构

- 使用 `src/` 布局：库代码在 `src/ares_tools/`，测试在 `tests/`，真实夹具在
  `tests/fixtures/ares_runs/` 和 `tests/fixtures/structures/`，文档在 `docs/`。
- `src/ares_tools/` 按 `cli`、`core`、`ares`、`results`、`plotting` 分层；精确布局、依赖
  方向和新增功能的放置规则见[源码架构](../architecture/SOURCE_ARCHITECTURE.md)。
- 开发/维护脚本放 `tools/`，不进入 wheel；CI 和发布工作流放 `.github/workflows/`。
- 生成物（`.venv/`、`__pycache__/`、构建产物、`*.egg-info`、`.pypirc`、`.env`）不提交；
  缓存、密钥和本地路径永远不进入 Git。
- 包名为 `ares-tools`、导入名为 `ares_tools`、命令为 `arestools`，三者不要混用。
- 新增模块前先检查架构中的层级和依赖方向；新增顶层文件前先检查是否应放入既有目录。
- 一次性实验、个人脚本和未验证数据不进入源码目录；需要保留的复现材料放任务文档或夹具，
  并记录来源。

参考：Python Packaging User Guide 的
[src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
和 [pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)。

## 3. 依赖和 Python 版本

- 基础运行时依赖为 `numpy>=1.26.4`、`toml>=0.10.2`、`ase>=3.24` 和 `matplotlib>=3.8.4`；
  没有运行时 optional extra。ASE 用于自动 1D/2D/3D k 路径，matplotlib 用于绘图。`spglib`
  不直接导入。
- 不引入 pandas、pymatgen、Rust/PyO3 或同类重依赖；新增依赖必须在设计/架构中说明
  必要性、体积、许可证和降级行为。
- 开发依赖为 `pytest`、`ruff`；验证命令以 `DEVELOPMENT.md` 为准。ASE 和 matplotlib 是基础
  依赖，缺失不是受支持的运行状态；退出码 6 保留给未来 optional 依赖。
- `requires-python` 是 Python 版本契约（当前 `>=3.10`）；改变最低版本需要设计/开放问题决定、
  测试矩阵证据和一次明确的兼容性说明。当前验证矩阵为 Python 3.10–3.15；ASE 的最低版本要求为
  `3.24`，更高 ASE 版本可能提高 Python 下限，由 pip 选择兼容版本。
- 不运行 ARES、DFT 或作业系统；不把外部求解器变成测试或运行时的硬依赖。
- 依赖不固定到单一版本；在 `pyproject.toml` 中声明经过兼容性验证的下限，由 pip 选择兼容
  版本。当某次结果依赖具体版本时，在任务测试记录中写下实际安装版本。

## 4. 对外接口与兼容性

对外契约包括：

- CLI 子命令名、参数语义、stdout/stderr 分工和退出码；
- ARES TOML 的大写名称、枚举编号和生成的配置结构；
- 报告的解析字段、数据文件 schema/列/单位、CSV/TSV/JSON 导出的顶层字段和列；
- Python 包顶层稳定导出：`AresRun`、`ResultReader`、`AresInput`、`EpcInput`、`main`、
  `run_menu`、结构读写与编辑、配置构建/检查/写入、结果定位/读取/导出/绘图函数、
  `inspect_run`、`inspect_payload` 和 `__version__`；内部模块不承诺稳定。

规则：

- 命令行映射和数据格式遵循设计；重命名命令、改变退出码、改变导出列/单位或降低 schema
  兼容性都必须先更新设计/架构，再提供测试和迁移提示。
- 需要弃用时，优先保留旧行为并给出明确警告，说明替代用法和计划移除的版本；不要在补丁
  版本中静默删除。参考 [PEP 387 – Backward Compatibility](https://peps.python.org/pep-0387/)
  和成熟项目的弃用实践（例如 pytest、Requests 的变更记录）。
- ARES 输入名称表和枚举编号只允许**追加**；不能重排/复用旧编号。遇到不支持的
  ARES 报告/数据 schema，明确报错；不得猜测列或静默降级。
- 版本号遵循 [PEP 440](https://peps.python.org/pep-0440/)；包版本由
  `src/ares_tools/__init__.py` 提供，`pyproject.toml` 使用动态读取，发布时检查实际元数据。
  预 1.0 版本的接口变化必须在文档和变更说明中记录，不能以“还没到 1.0”为理由隐藏变化。

## 5. 配置、数据与安全规则

- **ARES 文本规则**：解析接受 ARES 的大写名称和规范小写名称；枚举值接受 ARES 枚举词或数字，
  布尔值接受 `true`/`false` 或 `1`/`0`，字符串/路径保持字符串。本软件生成的一律是大写名称、
  数字枚举和 `true`/`false`。同一表
  内同一字段不能同时出现大小写两种写法。这套规则只由 `ares/vocabulary.py` 实现，见
  [软件架构第 5 节](../architecture/SOFTWARE_ARCHITECTURE.md#5-ares-词表与输入格式规则)。
- **不猜**：除明确文档化的 `<LABEL>.upf` 默认赝势约定外，不猜赝势、泛函、文件名、产物路径或
  源态匹配。产物只从报告和配置解析，报告缺失或格式不支持时失败；不解析 `.log` 获取科学数据。
- **不静默覆盖**：数据/配置写入先写临时文件再原子替换；`config apply` 有备份和冲突检查；
  覆盖需要明确的 `--force`/`--replace`。写入失败必须保持原文件不变。
- **单位与精度**：数据文件保留 ARES 单位声明和原始精度；解析、导出、绘图不私自换算或
  截断。单位写入列元数据。
- **真实夹具**：解析器和格式测试使用真实 ARES 输出的小型夹具，记录夹具来源、输入、
  单位、命令和校验和；不提交受限 VASP 数据、波函数或大二进制。
- **安全**：不提交凭据、秘密环境变量、受限源码或数据；不使用 `eval`/`exec`/`shell=True`
  处理外部输入；库代码不做网络访问。

## 6. 文档与记录规范

- `docs/README.md` 是索引，开始任务先读它及 `AGENTS.md`/`DEVELOPMENT.md`。
- 一个任务使用一组三件套：`<TASK>_STATUS.md`（状态/阶段/恢复点）、`<TASK>_TESTING.md`
  （验收矩阵/证据）、`<TASK>_OPEN_QUESTIONS.md`（决策/备选/影响）。`<TASK>` 使用简短
  大写名。
- 架构、实施、测试和开放问题文档默认中文；`AGENTS.md`、`DEVELOPMENT.md` 和开发流程为
  英文；符号、路径、命令、单位和证据保持原样。Git 主题使用英文
  `type(scope): description`。
- 行为改变时同步更新设计/架构、任务记录和相关指南；设计中的待确认项解决后更新
  [开放问题记录](../open-questions/DESIGN_OPEN_QUESTIONS.md) 并在设计章节注明。
- 文档中的命令和链接必须可执行/可解析；不复制会过期的大段日志，改为引用夹具和证据路径。
- 文档只保留当前有效的规则和有意保留的历史；失效内容应标记或删除，不让规范变成沉积层。
- README 和使用指南只写用户可见的用法和示例；内部默认值、算法、类/常量名和测试证据放到
  架构、实现或测试文档。Python API 文档写公开接口、参数和行为。

## 7. 测试和验收标准

- 每个行为版本至少具备：正常路径测试、错误/退出码测试、与夹具或已知结果的对照；
  配置要覆盖备份、原子替换和拒绝覆盖；CLI 要覆盖非 TTY、stdout 纯净和 stderr 诊断。
- 测试必须离线、非交互，不依赖真实 ARES 可执行文件；真正需要求解器的验证单独记录，不伪装
  成单元测试。
- 正常检查为 `python -m pytest`、`ruff check .`、`ruff format --check .`；CLI 变更还要
  运行 `arestools --version` 和受影响子命令；打包变更还要在干净环境中安装基础包并验证
  基本运行。
- 未运行、跳过或阻塞的验收项必须在任务测试记录中写明原因；不能把未验证范围写成通过。
- 断言只能因为经过确认的契约改变而改变；不得为让当前实现通过而放宽真实科学容差或删除
  必要测试。

## 8. Git 与变更流程

- `main` 保存已验收的基线；功能/行为变更在 `feat/<task>`、修复在 `fix/<task>`、纯文档在
  `docs/<task>` 分支上完成，按开发流程提交 R0 和每个可验收阶段。
- 提交主题使用 `type(scope): description`，类型包括 `feat`、`fix`、`docs`、`test`、
  `refactor`、`perf`、`build`、`ci`、`chore`、`revert`；一次提交只包含一个可恢复意图。
- 不把个人本地上下文、密钥、IDE 配置或未审核的生成物提交；不修改他人的未提交变更。
- 只有用户明确要求时才 push；合并前在最终候选上重跑受影响检查，并复核代码/文档一致性。
- 代码审查至少检查：契约与设计是否一致、名称/编号是否有来源、错误路径、测试证据、文档
  更新和是否有静默降级。

## 9. 版本和发布流程

发布前（版本发布是独立任务）：

1. 确认任务/开放问题中没有阻塞项，设计/架构/指南与代码一致，工作树干净。
2. 更新 `src/ares_tools/__init__.py` 的版本号（PEP 440），更新面向用户的文档和变更说明。
3. 运行完整检查并在干净环境构建 wheel/sdist；验证 `pip install ares-tools` 的导入、入口点
   和版本输出。
4. 核对 `pyproject.toml` 元数据、构建出的 `METADATA`、版本输出与 `__version__` 一致。
5. 只有用户确认后才打 tag、发布或 push；记录发布证据和支持的 ARES 输入/输出格式范围。

不把发布脚本写成默认动作，也不在任何检查中自动联网或上传包。

## 10. 交互菜单与表单

- 菜单动作只收集参数、打印等价命令行并调用同一个 `main(argv)`；不复制业务校验。
- 任何带可设置参数的菜单操作使用状态化表单：顶部固定显示 `Current settings`，设置项可反复
  修改，草稿在菜单会话内保留。命令失败时留在当前表单，保留全部设置并显示 CLI 诊断；成功后
  才退出菜单。
- 任务专属设置（如 nscf 的 PAO 附加、pao 的 PAO 参数、optics 的光学参数、vc-relax 的
  晶格自由度）必须随任务出现在摘要和表单中；没有用到时不冒充已生效。
- 表单新增或修改后至少测试：初始摘要、设置项持久化、失败后回到同一表单并保留设置、成功
  退出、等价 argv。Help/Version 等无设置项动作可保持一次性执行。
- 菜单提示要让新手能看懂：缩写先写全称或含义，再给具体例子；长说明按逻辑拆成多行（例如
  `Path source` 的 text/file/auto 分三行），不要把多个选项和例子挤在一行。
- 这条规则适用于后续所有菜单功能；不要用一次性连续提示或失败后丢设置的流程代替状态化表单。

## 11. 参考文档

- Python 官方：[PEP 8](https://peps.python.org/pep-0008/)、
  [PEP 257](https://peps.python.org/pep-0257/)、
  [PEP 484](https://peps.python.org/pep-0484/)、
  [PEP 387](https://peps.python.org/pep-0387/)、
  [PEP 440](https://peps.python.org/pep-0440/)、
  [PEP 621](https://peps.python.org/pep-0621/)。
- [Python Packaging User Guide](https://packaging.python.org/)。
- [pytest 文档](https://docs.pytest.org/en/stable/) 与
  [Ruff 文档](https://docs.astral.sh/ruff/)。
- [NumPy 文档风格](https://numpydoc.readthedocs.io/en/latest/format.html)。
- [Requests 发布历史](https://requests.readthedocs.io/en/latest/community/updates/) 和
  [pytest 向后兼容政策](https://pytest.org/en/stable/backwards-compatibility.html) 的兼容性实践。
