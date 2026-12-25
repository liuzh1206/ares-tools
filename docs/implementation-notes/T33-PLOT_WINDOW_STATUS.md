# T33-PLOT_WINDOW 状态

- 状态：进行中（R0）
- 任务：`T33-PLOT_WINDOW`

## 计划

1. 在 `plot_bands` 增加可选 `energy_min`/`energy_max`，只设置 y 轴范围。
2. `bands plot` 增加 `--energy-window MIN MAX`，默认不设置；补校验和帮助。
3. 增加 API/CLI 测试，更新 T08/T32 文档。
4. 在 cicd 上生成窄窗口能带图并确认数据未被过滤。
