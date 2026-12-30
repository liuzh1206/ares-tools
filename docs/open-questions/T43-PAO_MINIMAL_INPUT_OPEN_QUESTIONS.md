# T43-PAO_MINIMAL_INPUT 开放问题

- 设计：[T43-PAO_MINIMAL_INPUT](../architecture/T43_PAO_MINIMAL_INPUT.md)
- 状态：已决（任务已完成）

## 已决定

### OQ-01 最小输出包含哪些块

- 决定：只写 `[control]` prefix/outdir、`[pao]`，以及 `pao_bands` 所需的 `[kpoints]`。
  不写 calculation、structure、species、system、electrons、output 等块。
- 理由：ARES2026 `ares-pao` 读 `<outdir>/<prefix>.input.toml` 快照补齐上下文；用户明确要求
  最小输入。
- 影响：`_prepare_pao_config`、测试和文档。

### OQ-02 outdir 重定位

- 决定：来源 outdir 相对来源输入目录解析，输出相对输出输入目录重写；prefix 保持；缺省用
  ARES 的 `ares`/`./`。
- 理由：properties 输入可能放在其他目录，outdir 必须仍指向同一快照/模型。
- 影响：生成文档和路径保护。

### OQ-03 k 点来源

- 决定：仅 `pao_bands=true` 写 `[kpoints]`；优先来源输入 line kpoints；若来源是最小 PAO
  输入且自身无 kpoints，则读取快照 line kpoints 复制；其他缺失或非 line 报错。
- 理由：ARES 只对 pao_bands 读取输入 kpoints；最小来源的有效 kpoints 可能只在快照中。
- 影响：生成、错误提示和 `config check` 的 line 判定。

### OQ-04 快照覆盖

- 决定：输出路径等于来源快照 `<outdir>/<prefix>.input.toml` 时拒绝。
- 理由：快照是 `ares-pao` 的上下文，不能被生成的输入覆盖。
- 影响：`_guard_derived_output`、测试。

### OQ-05 丢弃块的未知字段

- 决定：只对实际写出的 control/pao/kpoints 报告未知字段；被丢弃块中的未知字段不再提示。
- 理由：最小输出不包含这些块，提示已写出的内容才有意义；来源文件本身仍可由用户保留。
- 影响：生成 notices 和测试。

### OQ-06 是否保留 `[output]`

- 决定：不保留。`ares-pao` 的 bands/DOS 保存开关从快照的 `[output]` 继承；用户要显式控制时
  可在生成输入中自行加块。
- 理由：符合用户“只提供 outdir prefix 和 pao 块”的要求。
- 影响：文档和输出形态。

### OQ-07 最小输入检查

- 决定：`config check` 接受“无 calculation、pao_bands=true、line kpoints”的最小 PAO 输入，
  不报“只有 bands/nscf/pao 才能用 line”的 warning。
- 理由：`ares-pao` 输入通常不写 calculation；错误 warning 会误导用户。
- 影响：`_check_task_consistency` 和验证测试。

### OQ-08 最小输入的 species 要求

- 决定：`config check`/`AresInput.validate()` 对满足最小 PAO 输入判定（control 有
  `prefix`/`outdir`、无 `structure`、无 `species`）的文档不报缺 species；快照提供结构、
  赝势和电子态。其他输入继续要求 species。
- 理由：用户要求 `ares-pao` 输入只提供 prefix/outdir、`[pao]` 和必要的 k 点；最小输入
  无法也无需重复 species，`from_pao_properties().validate().ok` 必须保持。
- 影响：`_check_normalized_document`、共享判定和测试。

## 非阻塞

本任务没有阻塞当前实现的未决问题。
