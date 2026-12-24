# 设计阶段待确认项

- 来源：[项目设计](../architecture/ARES_TOOLS_DESIGN.md)（原第 12 节及第 1 节）
- 状态：跟踪中
- 说明：这些事项在实现对应功能前必须冻结。确认后更新对应设计章节，并把本项标记为
  `decided`；不再需要决策的标记为 `deferred` 并写明原因。

| ID | 问题 | 状态 | 最晚决策阶段 | 涉及模块 |
| --- | --- | --- | --- | --- |
| OQ-01 | ARES 报告/产物字段的确切文件名、schema 与 `inspect` 依赖字段 | open | `INSPECT` R0 | `artifacts`、`schemas`、`bands`、`dos`、`optics` |
| OQ-02 | `config apply` 第一版是否只支持顶层 section | open | `CONFIG_APPLY` R0 | `config` |
| OQ-03 | 派生配置中 `save_eigen`/`save_bands`/`save_dos` 的默认值 | open | `CONFIG_DERIVE` R0 | `config` |
| OQ-04 | 是否需要显式 `--with-ares` 配置校验入口 | open | `CONFIG_DERIVE` R0 | `cli`、`config` |
| OQ-05 | 第一版是否加入一维/二维手动路径辅助 | open | `KPOINTS_LINE` R0 | `kpoints` |
| OQ-06 | 包名、导入名和命令的 PyPI/内部占用与发布流程 | open | 首次发布前 | 打包与发布 |
| OQ-07 | 支持的 Python 版本与 CI 环境矩阵 | open | 首次 CI 任务 | 打包、CI |

## OQ-01 ARES 报告与产物 schema

- 分歧：设计只给出 `ares.json` 示例和 `--json` 输出示例，未冻结真实字段名、版本号、产物
  清单格式及缺少必需字段时的行为。
- 备选：以现有 ARES 输出的一个真实版本为 schema 1 基线；或第一版同时支持多个版本。第一版
  采用单基线并要求不支持的版本明确失败，除非真实输出证明需要多版本。
- 影响：没有冻结前，`inspect`、各解析器和导出格式的列/单位约定都不能安全实现。
- 下一步：从 ARES2026 checkout 的小型真实算例提取报告和产物，记录 ARES 版本/提交、输入、
  单位、提取命令和校验和，写入 `INSPECT` 测试记录。

## OQ-02 config apply 的嵌套范围

- 分歧：第一版只允许追加/替换不存在的顶层 section，还是允许 `[output.electrostatic]` 等
  嵌套表。
- 备选：只支持顶层 section，嵌套结构明确报错并提示手工合并；或引入 `tomlkit` 做结构化
  编辑。第二项会新增依赖并与“第一版不引入 `tomlkit`”冲突。
- 影响：影响 `config apply` 的解析、文本边界、备份和测试范围。
- 下一步：在 `CONFIG_APPLY` R0 用首批真实 `ares.toml` 确认存在的 section 形态。

## OQ-03 派生配置的输出开关默认值

- 分歧：`save_eigen`、`save_bands`、`save_dos` 在 `nscf`/`bands`/`dos`/`pdos`/`optics`
  派生配置中的默认值未定义。
- 备选：沿用源 SCF 配置；按任务设置最小必需开关；或要求用户显式指定。设计已明确
  `optics` 不能设置 `save_eigen=true`，且不自动增大 `nbnd`。
- 影响：错误默认值会生成缺少产物或写出不必要数据的配置。
- 下一步：在 `CONFIG_DERIVE` R0 对照 ARES 实际任务语义和真实输出确认。

## OQ-04 显式 ARES 校验入口

- 分歧：是否提供 `--with-ares`，显式调用 ARES 检查生成的配置；该入口不得默认执行。
- 备选：第一版不提供，用户在外部运行 ARES 检查；或提供显式开关并记录版本与输出。
- 影响：涉及 CLI 表面、可选可执行文件发现、错误转义和测试方式；不能把 ARES 变成测试或
  默认运行时的硬依赖。
- 下一步：在 `CONFIG_DERIVE` R0 决定并记录。

## OQ-05 一维/二维手动路径辅助

- 分歧：第一版只接受用户手写 `--path`，还是提供一维/二维常见路径辅助。
- 备选：只接受手动路径；或增加仅基于结构维度的路径建议但仍允许手动覆盖。
- 影响：自动路径仅支持三维 bulk（`seekpath`）；一维/二维自动路径不在非目标范围外也应
  避免被误当作三维路径。
- 下一步：在 `KPOINTS_LINE` R0 决定。

## OQ-06 包名与发布流程

- 分歧：`ares-tools`、`ares_tools`、`arestools` 是否已在目标 PyPI 或内部索引可用，以及发布
  流程和版本兼容说明。
- 影响：影响打包元数据、安装测试、发布文档和 `--version` 输出。
- 下一步：首次发布前确认仓库/索引占用，并记录发布检查清单。

## OQ-07 Python 版本与 CI 矩阵

- 分歧：设计建议 Python 3.9+，但“实现前以 CI 环境确认”；当前没有 CI 配置。
- 备选：维持 `>=3.9` 并在后续 CI 验证多个版本；或提高最低版本以减少兼容负担。
- 影响：影响语法/类型注解风格、测试环境、打包依赖和验证证据。
- 下一步：在首次 CI 任务中确定并更新 `pyproject.toml`、`DEVELOPMENT.md` 和测试记录。
