# T04-INSPECT 状态

- 任务：`T04-INSPECT`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`eec142c`
- 当前阶段：R1
- 第一个未完成阶段：R1
- 设计：[T04-INSPECT 设计](../architecture/T04_INSPECT.md)
- 测试矩阵：[T04-INSPECT 测试](../testing/T04-INSPECT_TESTING.md)
- 开放问题：[T04-INSPECT 开放问题](../open-questions/T04-INSPECT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、数据模型、错误/路径规则、夹具计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 配置最小读取、运行上下文、报告解析、产物发现、CLI、真实夹具和测试 | R0 | 目标测试通过，任务文档同步 | 进行中 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T01-CLI_BASELINE`：公共运行选项、异常层级、退出码和 CLI 骨架。
- `T02-VOCABULARY`：输入配置名称和枚举规范化。
- 后续消费方：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T07-EXTRACT_OPTICS`。

## 当前范围与实际缺口

- 尚无 `config.load`、`artifacts.inspect_run` 和 `inspect` 子命令。
- `tests/fixtures/ares_runs/` 目前只有占位文件。
- T04 不解析科学数据文件，不实现配置生成/检查/合并，也不运行 ARES。

## 已决定

- 输出路径统一解析为绝对路径。
- 报告必需字段、可选 `system` 计数、报告产物缺失时 `exists: false` 的规则见设计第 4、5 节。
- 配置读取统一放在 `ares.config.load`。

## 下一步

R1：实现配置最小读取、报告解析、产物发现、`inspect` CLI、真实验收夹具和测试矩阵。
