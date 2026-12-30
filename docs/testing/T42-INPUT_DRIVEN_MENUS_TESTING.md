# T42-INPUT_DRIVEN_MENUS 测试矩阵

- 任务：`T42-INPUT_DRIVEN_MENUS`
- 基线：`feat/ares-io-sync@28fafdf`；ARES2026 `feef85f2f`；ARES-EPC `7907333`
- 设计：[T42-INPUT_DRIVEN_MENUS](../architecture/T42_INPUT_DRIVEN_MENUS.md)

## 验收行

| ID | 场景 | 检查/证据 | 状态 |
| --- | --- | --- | --- |
| STATE-A1 | ARES 输入状态 | calculation、prefix/outdir、kpoints、nbnd、nspin、lspinorb、output、pao 被解析；缺省和显式值正确；无效输入报错 | 通过（`test_input_state`） |
| STATE-A2 | 原生结果可用性 | SCF/bands/nscf/dos/pdos/optics 与 save 开关、disk_io 的映射；`true` 未连接和显式 `false` 不列出 | 通过（`test_result_availability`） |
| STATE-A3 | PAO 结果可用性 | 各 PAO 功能开关、bands/DOS save 开关、line kpoints、topology 模式、emissivity/optics 依赖、参数化 cond/linresp | 通过（`test_result_availability`） |
| STATE-A4 | 最小 PAO/Snapshot | 最小 PAO 输入从 `<outdir>/<prefix>.input.toml` 读取有效 output/kpoints；快照缺失/无效的错误边界 | 通过（`test_input_state`） |
| STATE-A5 | EPC 结果可用性 | calcType、calcRun、phonon/elph 功能、superconductor 方法和 Tc 搜索；preprocess 不列属性结果 | 通过（`test_result_availability`） |
| STATE-A6 | 输入缺失/不可解析 | 缺省配置保持旧行为；存在但无效的输入显示错误；表单设置保留 | 通过（`test_input_state`、菜单错误/失败保持测试） |
| CLI-A1 | 单 kind 回归 | bands/DOS/optics/PAO/EPC 原有默认输出和文件名不变 | 通过（既有 CLI 测试） |
| CLI-A2 | 多 kind 提取 | `--kind` 重复、去重保序；多个 kind 写入目录/default 文件；`--force`、spin `.dat` 拆分 | 通过（`test_result_selection_cli`） |
| CLI-A3 | 多 kind 绘图 | 每 kind 默认图片名、输出目录、`--show` 语义 | 通过（`test_result_selection_cli`） |
| CLI-A4 | 输入推导 | PAO 有配置无 kind 时按可用 PAO kind；EPC 用 `--config` 推导；无输入仍保持用法错误 | 通过（`test_result_selection_cli`） |
| CLI-A5 | 错误路径 | `--file` 与多 kind 冲突、非目录 `-o`、多 kind 写 stdout 冲突、空可用 kind | 通过（`test_result_selection_cli`） |
| MENU-A1 | 数字多选 | `1,2`、`1-3`、空格/逗号、名称/唯一前缀；越界、倒序和重复输入 | 通过（菜单与解析测试） |
| MENU-A2 | 结果菜单可用性过滤 | 只显示输入启用的受支持 kind；无可用时阻止提交；`--file` 兜底 | 通过（PAO/optics 与 bands/DOS 菜单测试） |
| MENU-A3 | 默认和重置 | 有效输入默认全选；无输入旧默认；配置/目录变化重置；未变化保留用户选择 | 通过（菜单与 `_sync_result_kinds` 测试） |
| MENU-A4 | 生成表单回填 | NSCF/PAO projection/UV 从源回填可编辑设置；未手动编辑才回填；未显示源设置保留 | 通过（`test_generation_menu_state`、`test_cli`） |
| MENU-A5 | 概要与失败保持 | 结果和生成表单显示源状态摘要；CLI 失败后保留草稿并回到同一表单 | 通过（结果/生成菜单测试） |
| MENU-A6 | EPC 结果表单 | EPC 输入字段、可用 kind、多选与等价的 `--config`/多 `--kind` argv | 通过（`test_result_menu`） |
| DOC-A1 | 文档 | USAGE、T37/T39、README/PYPI_README、发布说明、任务表一致 | 通过 |
| VER-A1 | 全量验证 | `pytest` 1105 passed；`ruff check .`、`ruff format --check .` 通过 | 通过 |

## 基线风险

- ARES 输出策略有任务连接和显式 `true` 错误；本工具只镜像可用性，不复制完整校验。
- PAO 最小输入的 `[output]` 和 `[kpoints]` 来自快照；测试使用现成快照夹具构造，真实
  运行夹具仍需按 T41 的来源记录。
- 结果菜单现有测试按字段编号提交；新增字段和合并 DOS 菜单会更新这些测试，但单 kind
  CLI 行为必须保持。
- 并行/多层分支：本任务基于 `feat/ares-io-sync`，不包含 T43 的最小生成修改。
