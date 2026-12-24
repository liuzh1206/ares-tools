# T06-EXTRACT_DOS 状态

- 任务：`T06-EXTRACT_DOS`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`bff3ed3`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T06-EXTRACT_DOS 设计](../architecture/T06_EXTRACT_DOS.md)
- 测试矩阵：[T06-EXTRACT_DOS 测试](../testing/T06-EXTRACT_DOS_TESTING.md)
- 开放问题：[T06-EXTRACT_DOS 开放问题](../open-questions/T06-EXTRACT_DOS_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、模型、解析/筛选/导出契约、CLI 和夹具计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 读取、Dataset 转换、CLI、真实夹具和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T04-INSPECT`：运行上下文、报告和产物发现。
- `T05-EXTRACT_BANDS`：共享 `Dataset`/export/fs 基础设施。
- `T01-CLI_BASELINE`：公共运行选项、异常层级、退出码和 CLI 骨架。
- 后续消费方：`T08-PLOTTING`。

## 当前范围与实际缺口

- `results/dos.py`、DOS/PDOS 解析、自旋选择、Dataset 转换和 `dos extract` CLI 尚未实现。
- 需要真实标量/自旋 DOS/PDOS 夹具，包含通道标签和自旋附加列。
- T06 不解析投影能带 `.bands.proj.dat`、不重算 DOS、不绘图、不读取 WFC/PAO。

## 已决定

- `--kind total|pdos` 默认 `total`；报告产物和 `--file` 都必须与 kind 对应。
- `--spin up|down` 仅用于自旋极化数据；标量数据只允许 `all`。
- 自旋选择只输出所选自旋列/通道，不保留全自旋 total/integrated；存在无 `s_z` 通道时报错。
- 复用 T05 的 Dataset/export/fs，不新增依赖；输出覆盖和源文件保护遵循 T05。

## 实现结果（R1）

- `core.schemas` 增加 `ARES_DOS_SCHEMA = 1`、`ARES_PDOS_SCHEMA = 1`。
- `results/dos.py` 实现 `read_total`、`read_projected`、`to_dataset`，保留 Fermi、spilling、
  `channel_angles`、通道标签/`s_z`/`j`/`m_j` 和自旋附加列。
- `dos extract` 实现 `--kind total|pdos`、`--spin all|up|down`、`--file`、格式输出、覆盖保护和
  源输入产物保护。
- 真实夹具 `pdos_si_gamma/` 和 `pdos_o2_spin/` 提交输入、报告、总 DOS 和 PDOS 数据。
- T06 目标测试：`60 passed`；全量：`289 passed`。
- R0 提交：`685af72 docs(dos): record T06 design and extraction contract`。
- R1 提交：`b2b6f33 feat(dos): extract total and projected density of states`。

## 下一步

任务已关闭；下一任务为 `T07-EXTRACT_OPTICS`。
