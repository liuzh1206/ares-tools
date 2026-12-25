# T28-NSCF_KPOINT_RULES 开放问题

## T28-OQ-01：`nscf` 是否还要求显式设置 k 点

- 决定：要求提供 k 点设置，但不限制模式。
- 理由：生成器需要明确 NSCF 采样；只放宽模式限制，不改变缺少 k 点时的现有工作流。

## T28-OQ-02：`dos`/`pdos`/`optics` 的 `line` 模式如何处理

- 决定：只给 warning，不拒绝生成；ARES 自身会拒绝不适用于任务的 `line` 模式。
- 理由：用户要求其他任务不因 k 点选择报错，同时保留可见提示。

## T28-OQ-03：`bands` 是否继续限制 line/explicit

- 决定：继续要求 `line` 或 `explicit`，这是能带路径生成的工具规则。
