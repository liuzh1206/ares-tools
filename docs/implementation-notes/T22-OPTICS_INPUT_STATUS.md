# T22-OPTICS_INPUT 状态

- 任务：`T22-OPTICS_INPUT`
- 分支：`feat/t22-optics-input`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T22-OPTICS_INPUT 设计](../architecture/T22_OPTICS_INPUT.md)
- 测试矩阵：[T22-OPTICS_INPUT 测试](../testing/T22-OPTICS_INPUT_TESTING.md)
- 开放问题：[T22-OPTICS_INPUT 开放问题](../open-questions/T22-OPTICS_INPUT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、字段/单位/互斥契约、测试矩阵 | `feat/t21-lattice-edit` 基线 | 设计冻结 | 已完成 |
| R1 | 词表、CLI、菜单、校验和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- 前置：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`。
- 后续消费方：无；PAO 性质计算（包括 PAO optics）由 T24 的独立入口生成；ARES 原生光学提取/绘图仍按 T07/T08 跳过。

## 已决定

- 使用 ARES 当前 Hartree 字段 `omega_max`/`npoints`/`broadening`，拒绝旧 eV 字段。
- 直接参数覆盖已有 `[OPT]` 的对应字段；fragment 仍整体替换。
- 直接参数和 fragment 互斥，且只允许 optics 任务。

## 实现结果

- `ares/vocabulary.py`：optics canonical 名称更新为 `omega_max`/`npoints`/`broadening`，保留
  `OMEGAMAX`/`NEDOS`/`CSHIFT` 大写别名；旧 eV canonical 字段不再接受。
- `ares/config.py`：新增直接光学参数合并、单位/范围校验、fragment 互斥和旧 eV 拒绝；
  `config.check` 使用 Hartree 范围检查并拒绝旧字段。
- `cli/main.py`：新增 `--optics-omega-max`、`--optics-npoints`、`--optics-broadening`。
- `cli/menu.py`：NSCF / PAO input generation 在 optics 目标下提供 direct/fragment 两种输入，
  direct 为默认方式、fragment 为补充入口；生成前确认、预检 warning 和状态颜色沿用 T20。
- 测试：`tests/test_config_derive.py`（内部语义）、`tests/test_nscf_input.py`、
  `tests/test_config_check.py`、`tests/test_cli.py` 覆盖直接参数、合并、互斥、旧字段和菜单。
- 全量：`773 passed`；`test_cli.py`：75 passed；ruff 通过。

任务已关闭。
