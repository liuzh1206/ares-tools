# T25-NSCF_INPUT 状态

- 任务：`T25-NSCF_INPUT`
- 分支：`dev`（用户要求不新建分支）
- 基线：`92397f7 feat(menu): support ranges in ares-pao task selection`
- 当前阶段：已完成（R2）
- 首个未完成阶段：无

## 范围

把固定势输入生成从 `config derive` 独立为 `arestools nscf` 和菜单第二项
`NSCF / PAO input generation`；`--task` 覆盖 `nscf`/`bands`/`dos`/`pdos`/`optics`。
菜单第 1 项改名为 `SCF/relax input generation`。`config derive` 的 CLI/菜单入口完全移除；
`config check`/`config apply` 保留。

## 排除

- 不运行 ARES；不解析 NSCF/bands/DOS/PDOS/optics 结果。
- 不改变 `config init`、`config check`、`config apply`。
- 不保留 `config derive` 兼容入口。

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 |
| --- | --- | --- | --- |
| R0 | 设计、命名、兼容决定、测试矩阵、开放问题 | 基线 | 文档冻结并提交 |
| R1 | `nscf` CLI（五种 calculation）、NSCF 菜单表单、菜单顺序/名称、移除 `config derive`、测试和用户文档 | R0 | 目标测试与全量检查通过 |
| R2 | Source SCF 自动读取菜单可改字段；自动值保持默认色，手动修改变绿 | R1 | 菜单回归、生成输入保留源态 |

## 实现结果

- `cli/main.py`：新增 `nscf` 命令；支持 `--task`、直接 k 点生成（复用 config init 的
  k 点参数）或可选片段、NBND、PAO 附加、optics 直接参数/fragment、`--dry-run`；删除
  `config derive` 子命令。
- `cli/menu.py`：顶层第 1/2 项改名，新增第二项 NSCF 状态化表单；k 点改为直接生成，
  不再要求片段文件；生成前确认并展示预检 warning；字段状态按红色/绿色/默认显示；删除
  `ConfigDeriveDraft`/Create new input 菜单项；配置菜单只保留 check/apply。
- 选定 Source SCF 后自动读取源配置的 K-points 和 NBND，未手动设置时填入表单但不显示为
  用户设置色；用户手动修改后字段和摘要变绿。结构、赝势、XC、nspin、cutoff、FFT grid
  等不在菜单中的源态参数继续由 `nscf` 保留，并以大写生成。
- Calculation 为 `bands` 时，选定 Source SCF 后 K-points 字段和摘要始终以 warning 色
  提示（即使源中可读到 line 路径）；用户手动设置后才转绿。
- `ares/config.py`：新增 `NSCF_TASKS`、直接 k 点 fragment 参数、源结构解析和受保护输入
  路径；内部 `derive_config`/`build_derived_config` 继续供 `nscf` 和 PAO 实现使用。
- 测试：`tests/test_nscf_input.py` 覆盖五种 calculation、直接 k 点、optics、默认输出、
  dry-run、错误路径；`tests/test_cli.py` 覆盖新菜单顺序、直接 k 点、确认/warning 预检和
  表单状态颜色；旧 `config derive` CLI 测试删除。

## 验证

- `tests/test_nscf_input.py`：`13 passed`。
- `tests/test_cli.py`：`86 passed`。
- `tests/test_pao_input.py`：`11 passed`。
- `tests/test_pao_properties.py`：`13 passed`。
- `tests/test_config_derive.py`：`51 passed`（内部推导语义）。
- `tests/test_vocabulary.py`：`47 passed`。
- 全量：`869 passed`。

## 后续基础设置更新（2026-12-30）

- 固定势目标写 `[SYS]`/`[ELEC]`/`[SYMMET]` 基础、任务 `[OUT]` 和 `optics` 的 `[OPT]` 默认；
  移除源 `FORCES`/`STRESS`；带 PAO 的 `nscf` 保留组装所需的 `SAVEWFC`/`SAVEEIG`。
- 测试：`tests/test_nscf_input.py` `15 passed`；`tests/test_config_derive.py` `56 passed`；
  全量 `1152 passed`。
