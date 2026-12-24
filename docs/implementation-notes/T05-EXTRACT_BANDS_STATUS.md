# T05-EXTRACT_BANDS 状态

- 任务：`T05-EXTRACT_BANDS`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`02a314f`
- 当前阶段：R1
- 第一个未完成阶段：R1
- 设计：[T05-EXTRACT_BANDS 设计](../architecture/T05_EXTRACT_BANDS.md)
- 测试矩阵：[T05-EXTRACT_BANDS 测试](../testing/T05-EXTRACT_BANDS_TESTING.md)
- 开放问题：[T05-EXTRACT_BANDS 开放问题](../open-questions/T05-EXTRACT_BANDS_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、模型、解析/筛选/导出契约、CLI 和夹具计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 读取、筛选、Dataset/export、CLI、真实夹具和测试 | R0 | 目标测试通过，任务文档同步 | 进行中 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T04-INSPECT`：运行上下文、报告和产物发现。
- `T01-CLI_BASELINE`：公共运行选项、异常层级、退出码和 CLI 骨架。
- 后续消费方：`T08-PLOTTING`。

## 当前范围与实际缺口

- 尚无 `results/bands.py` 解析/筛选/导出、Dataset/export 实现和 `bands extract` CLI。
- `config.load` 尚未接受 ARES line path 的混合类型数组；真实能带夹具需要该兼容。
- T05 不解析 DOS/PDOS/光学，不绘图，不重新计算本征值或能带。

## 已决定

- 默认产物优先级、筛选语义、Dataset/export、`--file` 和覆盖/强制规则见设计。
- Eigen 可选 `unavailable` 字段表示缺失；bands schema 1 隐式 spin 1。
- ARES line k 路径混合数组在配置读取层兼容。

## 下一步

R1：实现共享 Dataset/export/原子写、配置线路径兼容、能带解析/筛选、`bands extract` CLI、
真实夹具和测试。
