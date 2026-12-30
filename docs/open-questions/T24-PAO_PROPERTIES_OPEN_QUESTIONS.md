# T24-PAO_PROPERTIES 开放问题

> T41（2026-12-30）已按 ARES2026 删除 `pao_mode`/`pao_output`，`properties` 改为
> 接受可组装模型的输入且不写模式键；本文件中的模式决定属于历史记录。

- 设计：[T24-PAO_PROPERTIES](../architecture/T24_PAO_PROPERTIES.md)
- 状态：已完成（R2）

### T24-OQ-01：三个阶段如何命名

- 决定：顶层入口为 `pao projection`、`pao uv`、`pao properties`。文档使用
  “PAO 投影”“PAO U/V 迭代求解”“PAO 性质计算”。
- 不使用 “file mode” 或把第三阶段称为 “post-processing”。
- 影响：T23 规则由 `pao projection`/`pao uv` 和 `nscf --attach-pao` 提供；`config derive` 已移除。

### T24-OQ-02：PAO 参数如何覆盖

- 决定：不提供 PAO 片段文件；各阶段使用直接参数。投影和 U/V 使用直接字段，
  `properties` 另给常用性质任务和参数开关。
- 理由：菜单/CLI 必须能直接设置 `ares-pao` 性质计算；不再要求用户维护额外 TOML 片段。

### T24-OQ-03：`properties` 依赖什么

- 决定：`pao properties` 必须读取已有 PAO projection 输入：
  `control.calculation = pao` 且 `[pao].pao_mode = run`。它不重新生成投影。
- 目标固定为独立 `ares-pao`，输出 `pao_mode = files`。
- 理由：主程序已不兼容文件模式；投影之后的性质计算只能由 `ares-pao` 完成。

### T24-OQ-04：`ares-pao` 目标如何处理模型字段

- 决定：移除来源 projection 输入中的组装、U/V 迭代、restart、Hubbard-card 和 sparse 字段。
- 理由：`ares-pao` 不能重新投影或迭代；性质输入必须只描述已发布模型上的计算。
- 后续更新（T27，2026-12-25）：ARES2026 已允许 `pao_mode = files` 使用 `pao_sparse`；
  `pao_sparse` 不再移除，改为 files 模式的合法触发条件之一。

### T24-OQ-05：详细性质参数如何设置

- 决定：直接给出行参数和枚举：DOS/optics 网格与能窗、adaptive、JDOS smearing、
  transport、topology、conductivity 等；菜单先提供按编号多选的常用性质任务，支持 `1 2 3` 和 `2 4-6`。
- 理由：这些字段是当前 `ares-pao` 性质输入的组成；不引入片段文件。

### T24-OQ-06：菜单参数与 ARES 默认值

- 决定：`pao properties` 菜单提供 `Function parameters` 子菜单，按 DOS、optics、transport、
  topology、conductivity、fermi/doping 和任务文件分组设置全部直接参数；未设置时生成器补入
  ARES2026 `PaoConfig::default` 中对应任务的基础参数。
- 来源：ARES2026 commit `d9745854e` 的 `crates/ares-io/src/config/pao.rs`。
- 理由：每个性质功能的基础控制参数应显式出现在生成输入中，不能只保留任务开关；显式来源值、
  命令行值和菜单值必须优先于默认值。
