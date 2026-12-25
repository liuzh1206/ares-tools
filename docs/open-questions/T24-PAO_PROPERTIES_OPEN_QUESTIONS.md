# T24-PAO_PROPERTIES 开放问题

- 设计：[T24-PAO_PROPERTIES](../architecture/T24_PAO_PROPERTIES.md)
- 状态：已完成（R2）

### T24-OQ-01：当前 PAO 字段如何覆盖

- 决定：不复制 125 个独立 CLI 参数。`--pao-file` 接受 ARES2026 当前完整 `[pao]` 字段；
  常用性质任务另给直接布尔开关。菜单通过同一片段设置高级字段。
- 理由：当前 PAO 输入字段多且仍有扩展；逐项硬编码会与 ARES 持续漂移。
- 影响：词表必须完整登记当前字段；直接开关只覆盖最常用的性质任务。

### T24-OQ-02：来源必须是什么

- 决定：`pao run` 和 `pao files` 的来源必须是已有 PAO 模型输入：
  `control.calculation = pao` 且 `[pao].pao_mode = run`。
- 不提供从 SCF 直接跳到性质输入或文件模式的隐式投影。
- 影响：T23 继续负责 SCF/NSCF 到模型；T24 只消费已有模型。

### T24-OQ-03：文件模式如何处理模型组装字段

- 决定：来源模型中的组装、ACBN0/eACBN0、restart、Hubbard-card、sparse 字段在文件模式
  中移除；片段中显式提供这些字段则报错。
- 理由：ARES2026 文件模式不能重新投影或迭代，静默丢弃用户显式片段值会产生误导。

### T24-OQ-04：`pao run` 是否自动开启插值

- 决定：不自动改写。来源或片段没有 `pao_interp = true` 时，请求性质任务给出错误和
  修复提示。
- 理由：插值属于模型组装选择，不能由只生成性质输入的入口静默改变。
