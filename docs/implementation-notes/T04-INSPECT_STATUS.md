# T04-INSPECT 状态

- 任务：`T04-INSPECT`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`eec142c`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T04-INSPECT 设计](../architecture/T04_INSPECT.md)
- 测试矩阵：[T04-INSPECT 测试](../testing/T04-INSPECT_TESTING.md)
- 开放问题：[T04-INSPECT 开放问题](../open-questions/T04-INSPECT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、数据模型、错误/路径规则、夹具计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 配置最小读取、运行上下文、报告解析、产物发现、CLI、真实夹具和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T01-CLI_BASELINE`：公共运行选项、异常层级、退出码和 CLI 骨架。
- `T02-VOCABULARY`：输入配置名称和枚举规范化。
- 后续消费方：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T07-EXTRACT_OPTICS`。

## 当前范围与实际缺口

- `ares.config.load`、`ares.artifacts.inspect_run`/`inspect_payload` 和 `inspect` 子命令已实现。
- `tests/fixtures/ares_runs/scf_si_gamma/` 已加入真实 ARES SCF 夹具。
- T04 不解析科学数据文件，不实现配置生成/检查/合并，也不运行 ARES；这些属于后续任务。

## 已决定

- 输出路径统一解析为绝对路径。
- 报告必需字段、可选 `system` 计数、报告产物缺失时 `exists: false` 的规则见设计第 4、5 节。
- 配置读取统一放在 `ares.config.load`。

## 实现结果（R1）

- `config.load`：UTF-8/TOML 读取、词表规范化、I/O 与内容错误分层。
- `artifacts.inspect_run`：目录/配置/prefix/outdir/report 解析，schema 1 报告校验，产物发现和
  可选 `system` 计数。
- `artifacts.inspect_payload`：稳定 JSON schema 1。
- `inspect` CLI：文本摘要和 `--json`，非交互、错误映射复用公共入口。
- 真实夹具 `tests/fixtures/ares_runs/scf_si_gamma/`：2 原子 Si、Gamma、LDA、8 带、SCF 收敛；
  提交输入、报告、`.eigen.dat` 和 `.steps`，不在提交中包含 `.log`、WFC 或二进制状态。
- T04 目标测试：`41 passed`；全量：`151 passed`。
- R0 提交：`e3567e3 docs(inspect): record T04 R0 design and acceptance plan`。
- R1 提交：`e36d87b feat(inspect): implement run report inspection`。

## 下一步

任务已关闭；下一任务为 `T05-EXTRACT_BANDS`。
