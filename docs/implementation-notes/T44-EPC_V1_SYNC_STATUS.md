# T44-EPC_V1_SYNC 状态

- 任务：`T44-EPC_V1_SYNC`
- 分支：`feat/epc-v1-sync`
- 基线分支/提交：`main` / `09a2a4a`（0.5.0）
- ARES-EPC 基线：`7907333` → `10eba0bd`（v1.0.0，2026-12-30）
- 设计：[T44-EPC_V1_SYNC](../architecture/T44_EPC_V1_SYNC.md)
- 测试矩阵：[T44-EPC_V1_SYNC 测试](../testing/T44-EPC_V1_SYNC_TESTING.md)
- 开放问题：[T44-EPC_V1_SYNC 开放问题](../open-questions/T44-EPC_V1_SYNC_OPEN_QUESTIONS.md)
- 当前阶段：已完成
- 第一个未完成阶段：无

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 核对 ARES-EPC v1.0.0 的输入键、默认值和 `sc_tc` 结果契约，冻结设计和测试计划 | `main@09a2a4a` | 设计与任务记录提交 | 已完成 |
| R1 | 同步键表/默认值/注释、超导结果解析、真实夹具和测试 | R0 | 目标测试与全量检查通过 | 已完成 |

## 范围

- 更新 `ares/epc.py` 的 88 键注册表、常用/功能/方法默认值、字段注释和旧键错误。
- 更新 `results/epc.py` 以读取 ARES-EPC v1.0.0 的 `sc_tc` artifact，并根据 `method`
  区分 `sc-mad`/`sc-mcmillan`。
- 更新 EPC 输入/结果测试与夹具，并同步 T37/T38、用户文档和发布说明。

## 边界

- 不运行 ARES-EPC 作为测试步骤；不新增 EPC 计算结果 kind。
- 不解析 `ares_epc_run_summary.yaml`、内部工作流 YAML/DAT 或 HDF5 文件。
- 不保留预发布键名和 `sc_mad_tc`/`sc_mcmillan_tc` artifact 的兼容层。
- 不改 CLI 入口、菜单层级和 EPC 结果固定文件名。

## 后续入口

本次已完成的实现位于 `src/ares_tools/ares/epc.py` 的键表/defaults、
`src/ares_tools/results/epc.py` 的 artifact 映射和 `tests/fixtures/epc/` 夹具。
若再次同步 ARES-EPC，先从上游 `src/inputKeys.h` 和结果文档更新键表、夹具与测试，再
核对 `tests/test_epc_input.py` 与 `tests/test_epc.py` 并运行全量检查。
