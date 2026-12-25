# T23-PAO_PROJECTION 状态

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
- `cli/main.py`：新增 `--task pao`、`--attach-pao` 和 PAO 投影/ACBN0/EACBN0 选项。
- `--pao-file`：允许当前 ARES PAO 字段片段进入 model 创建路径；性质字段在 run 模式要求
  `pao_interp`。
- `cli/menu.py`：Create from existing config 在 pao 目标或 NSCF 附加 PAO 时询问常用 PAO 参数。
- 测试：`tests/test_pao_input.py`（13 passed）覆盖词表、SCF/NSCF 输入、U/V 依赖、来源约束、
  当前字段片段和菜单等价 argv；全量 `747 passed`。
- T24 的 PAO 性质计算（PAO optics/transport/DOS/H(k)）和独立 `ares-pao` 文件模式已由
  T24 单独实现。

任务已关闭。
