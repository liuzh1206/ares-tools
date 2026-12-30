# T23-PAO_PROJECTION 状态

> T41（2026-12-30）已按 ARES2026 删除 `pao_mode`/`pao_output`；本文件中的模式字段
> 属于 T23 历史记录，当前契约以 [T41-ARES_IO_SYNC](../architecture/T41_ARES_IO_SYNC.md)
> 为准。

- 任务：`T23-PAO_PROJECTION`
- 分支：`feat/t23-pao-projection`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T23-PAO_PROJECTION 设计](../architecture/T23_PAO_PROJECTION.md)
- 测试矩阵：[T23-PAO_PROJECTION 测试](../testing/T23-PAO_PROJECTION_TESTING.md)
- 开放问题：[T23-PAO_PROJECTION 开放问题](../open-questions/T23_PAO_PROJECTION_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、字段/约束/命令契约、测试矩阵 | `feat/t22-optics-input` 基线 | 设计冻结 | 已完成 |
| R1 | PAO 词表、SCF/NSCF 输入、U/V 选项、菜单和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- 前置：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`。
- T24-PAO_PROPERTIES 已单独实现；T23 不生成 `pao_mode="files"`，也不生成 PAO
  性质计算（包括 PAO optics）。

## 已决定

- `--task pao` 从 SCF 生成主程序模型输入；`--task nscf --attach-pao` 在 NSCF 输入附加 PAO。
- 只生成 `pao_mode="run"`；`files` 和性质输入由 T24 的独立入口生成。
- 直接 PAO 参数覆盖/合入目标 `[PAO]`；不改变源态参数。
- 源 `disk_io="none"` 拒绝；`pao` 目标拒绝源显式禁用 WFC/eigen。
- eACBN0 需要 ACBN0 和 V 来源；T23 不含 PAO 性质计算（包括 PAO optics、DOS/H(k) 等）。

## 实现结果

- `ares/vocabulary.py`：新增 `[PAO]` 名称、PAO 枚举和布尔路径。
- `ares/config.py`：新增 `pao` 目标和 PAO 直接参数合并/校验；支持 SCF→PAO 与
  `nscf --attach-pao`；检查 `disk_io="none"`、源 WFC/eigen 禁用、eACBN0 前置和 restart 约束。
- `ares/pao.py`：投影/U/V 补常用默认参数；`pao_basis`、`pao_threshold`、`pao_shift`、
  `pao_nspinor` 和 ACBN0/eACBN0 迭代参数均遵守显式值优先。
- `ares/input_comments.py`：为 PAO 字段提供 ARES2026 字段说明；枚举字段写明数值码含义。
- `cli/main.py`：新增 `pao projection`、`pao uv` 和 `nscf --attach-pao` 的直接选项。
- `cli/menu/`：`NSCF / PAO input generation` 菜单直接提供投影/U/V 设置（含 NBND 字段）和
  Attach PAO。生成前确认、warning 预检和字段/摘要状态颜色沿用 T20。
- 测试：`tests/test_pao_input.py`（11 passed）覆盖词表、SCF/NSCF 输入、U/V 依赖、NBND、
  来源约束和菜单等价 argv；`tests/test_cli.py` 覆盖 PAO 表单确认与预检 warning。全量
  `984 passed`。
- T24 另提供 `pao projection`、`pao uv` 直接入口，并实现 PAO 性质计算和独立 `ares-pao`
  性质输入；主程序不再承担投影之后的性质计算。

任务已关闭。

## 后续基础设置更新（2026-12-30）

- PAO 投影/U/V 输入（`calculation = pao`）保留源的 `[SYS]`/`[ELEC]`/`[SYMMET]` 并补齐
  缺失基础，但不写 `[OUT]`；`nscf --attach-pao` 的目标 `[OUT]` 基础显式保留
  `SAVEWFC`/`SAVEEIG`。`pao properties` 仍是最小 `ares-pao` 输入，不加 `[SYS]`。
- 测试：`tests/test_pao_input.py` `12 passed`、`tests/test_pao_properties.py` `57 passed`；
  全量 `1151 passed`。
