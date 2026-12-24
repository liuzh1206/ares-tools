# T05-EXTRACT_BANDS 状态

- 任务：`T05-EXTRACT_BANDS`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`02a314f`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T05-EXTRACT_BANDS 设计](../architecture/T05_EXTRACT_BANDS.md)
- 测试矩阵：[T05-EXTRACT_BANDS 测试](../testing/T05-EXTRACT_BANDS_TESTING.md)
- 开放问题：[T05-EXTRACT_BANDS 开放问题](../open-questions/T05-EXTRACT_BANDS_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、模型、解析/筛选/导出契约、CLI 和夹具计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 读取、筛选、Dataset/export、CLI、真实夹具和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T04-INSPECT`：运行上下文、报告和产物发现。
- `T01-CLI_BASELINE`：公共运行选项、异常层级、退出码和 CLI 骨架。
- 后续消费方：`T08-PLOTTING`。

## 当前范围与实际缺口

- `results/bands.py` 解析/筛选/导出、Dataset/export、原子写和 `bands extract` CLI 已实现。
- `config.load` 已兼容 ARES line path 的混合类型数组；标准 TOML 校验在其他写法上保持。
- T05 不解析 DOS/PDOS/光学，不绘图，不重新计算本征值或能带；这些留给后续任务。

## 已决定

- 默认产物优先级、筛选语义、Dataset/export、`--file` 和覆盖/强制规则见设计。
- Eigen 可选 `unavailable` 字段表示缺失；bands schema 1 隐式 spin 1。
- ARES line k 路径混合数组在配置读取层兼容。

## 实现结果（R1）

- `ares.config.load` 增加 ARES line path 混合数组兼容读取；其他 TOML 规则保持。
- `core.schemas` 增加 `ColumnSpec`/`Dataset` 和 Dataset/ARES 数据 schema 常量。
- `core.export` 实现 CSV/TSV/JSON 渲染；`core.fs` 实现默认拒绝覆盖的原子文本写入。
- `results/_common` 实现结果表通用头字段和 `unavailable` 解析。
- `results.bands` 实现 eigen/bands schema 1/2 读取、自旋/带/能量筛选和 Dataset 转换。
- `bands extract` 实现报告产物选择、`--file`、筛选、`--format`、输出文件和源文件保护。
- 真实夹具 `bands_si_gamma/` 和 `bands_o2_spin/` 提交输入、报告、bands/eigen 数据。
- T05 目标测试：`85 passed`；全量：`229 passed`。
- R0 提交：`8acfbf2 docs(bands): record T05 R0 design and extraction contract`。
- R1 提交：`4bd7139 feat(bands): extract eigen and band tables`。

## 下一步

任务已关闭；下一任务为 `T06-EXTRACT_DOS`。
