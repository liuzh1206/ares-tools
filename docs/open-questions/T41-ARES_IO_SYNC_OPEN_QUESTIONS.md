# T41-ARES_IO_SYNC 开放问题

## 已决定

### OQ-01 旧 PAO 键

- 问题：来源输入仍含 `pao_mode`/`pao_output` 时如何处理。
- 决定：明确报错，提示删除；不静默转换，也不把它们复制到生成输出。
- 理由：ARES2026 已按未知 `[pao]` 键拒绝这两个字段，静默转换会掩盖来源仍然无效的问题。
- 影响：`pao.py`、`config.py`、`cli` 生成路径和测试。

### OQ-02 PAO 来源识别

- 问题：删除模式键后 `pao properties --from` 如何确认来源是可组装模型的输入。
- 决定：接受 `calculation = "pao"`，或带 `[PAO]` 组装表且任务属于 ARES 支持的电子计算的
  输入；来源不得已经含 files 工作。
- 理由：ARES2026 的组装阶段由入口决定，`scf`/`nscf` + `[PAO]` 也会生成模型；保持
  `calculation = "pao"` 单一限制会拒绝新 ARES 可用的投影来源。
- 影响：`check_pao_model_source`、菜单/CLI 帮助和文档。

### OQ-03 空 `[PAO]`

- 问题：删除模式后投影输入是否还需要写模式。
- 决定：不写任何模式；`[PAO]` 空表保留，由 ARES 按默认组装配置处理。
- 影响：`build_derived_config`、`nscf --attach-pao`、`AresInput` 渲染测试。

### OQ-04 最小/分层输入

- 问题：是否在 ares-tools 中生成或合并 `<prefix>.input.toml` 支撑的最小 PAO 输入。
- 决定：本任务不做；ares-tools 继续生成完整输入。ARES2026 仍接受完整输入。
- 后续：若要生成最小输入，需要单独实现快照读取、结构/赝势记录验证和合并语义。

### OQ-05 FFT 字段校验

- 问题：是否在 `config check` 中复制 `fft_y_ranks`/`fft_groups`/`fft_split_2d` 的
  G 并行约束。
- 决定：本任务只把字段加入词表和布尔类型；不加拓扑/带宽/能力组合校验，由 ARES 负责。
- 理由：这些约束依赖解析后的 MPI/G/带数状态，不是本地 TOML 静态检查的稳定契约。

### OQ-06 `pao_bands` 的 k 路径

- 问题：`properties --pao-bands` 是否继续复制来源网格 k 点。
- 决定：不；ARES2026 要求 line 路径。输出输入没有 line `[kpoints]` 时在生成阶段报错。
- 影响：`build_pao_config`/`generate_pao_config` 和测试；不使用 band 任务时不额外要求。

### OQ-07 新产物与报告字段

- 问题：是否把 `.input.toml`、`.pao.log`、`.pao.json`、`g_parallel`、`artifact_digests`
  全部建模进 inspect。
- 决定：新增三个产物 kind 以正确分类和扫描 prefix；报告可选字段不解析。
  `.pao.log` 不作为科学数据读取，`.pao.json` 不解析模型内容。

## 非阻塞

本任务没有阻塞当前实现的未决问题。

