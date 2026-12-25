# T25-NSCF_INPUT 开放问题

- 设计：[T25-NSCF_INPUT](../architecture/T25_NSCF_INPUT.md)
- 状态：R0
- 结论：无阻塞项。

### T25-OQ-01：菜单第 1、2 项的名称

- 决定：第 1 项为 `SCF/relax input generation`（覆盖 scf/relax/vc-relax/md），第 2 项为
  `NSCF input generation`。
- 理由：两项都属于输入文件生成；`config derive` 的其他任务和 PAO 入口也保持各自名称。
- 影响：顶层菜单第 2 项及其后所有条目编号顺延；相关菜单测试和用户文档同步更新。

### T25-OQ-02：是否移除 `config derive --task nscf`

- 决定：不移除。新增 `nscf` 作为主入口，`config derive --task nscf` 保留兼容。
- 理由：现有脚本和 T23 的 NSCF+PAO 附加路径依赖该命令行入口；移除不是本次要求。
- 影响：文档同时说明主入口和兼容路径。

### T25-OQ-03：NSCF 表单是否支持 PAO 附加

- 决定：支持。`Attach PAO block` 为 yes 时显示并合并直接 PAO 设置，复用 T23 规则。
- 理由：避免 NSCF 独立后丢失原 NSCF+PAO 能力。
- 影响：NSCF 表单和 `nscf` CLI 都需要直接 PAO 选项。
