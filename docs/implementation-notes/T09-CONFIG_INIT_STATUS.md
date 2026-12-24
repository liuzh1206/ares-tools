# T09-CONFIG_INIT 状态

- 任务：`T09-CONFIG_INIT`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`27a6a75`
- 当前阶段：R1（待开始）
- 第一个未完成阶段：R1
- 设计：[T09-CONFIG_INIT 设计](../architecture/T09_CONFIG_INIT.md)
- 测试矩阵：[T09-CONFIG_INIT 测试](../testing/T09-CONFIG_INIT_TESTING.md)
- 开放问题：[T09-CONFIG_INIT 开放问题](../open-questions/T09-CONFIG_INIT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、CLI、生成/路径/安全契约和测试计划 | `main` 基线 | 设计冻结 | 已完成（用户已确认设置范围） |
| R1 | `config init`、配置生成、校验、测试和真实使用验证 | R0 | 目标测试通过，任务文档同步 | 待开始 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T01-CLI_BASELINE`：公共 CLI、异常层级和退出码。
- `T02-VOCABULARY`：ARES 名称/枚举读写；T09 需要补充 vdW recipe 映射。
- `T03-STRUCTURES`：`ares.cell` 结构读取和物种/原子信息。
- 后续消费方：`T10-CONFIG_DERIVE`。

## 用户已确认

- 自旋：`--nspin 1|2|4`、`--lspinorb`、`--starting-magnetization`、`--spin-angle`。
- DFT+U/V：物种级和原子级 Hubbard、`--v-pairs`、`--dftu-formulation`、
  `--dftu-projector`。
- vdW：未指定时默认 `VDWCORR = 0`（none）；可选 D3/D3M recipe；不支持 D2 的逐物种
  C6/半径参数。
- hybrid：只通过 `--input-dft`/`--xc-backend` 设置；不暴露 `[ADV.EXX]` 高级参数。
- 输出：默认 `ares.toml`；覆盖需 `--force`；`STRUCT`/`PPDIR` 路径相对输出 TOML。

## 当前范围与实际缺口

- `config init`、配置文档构建、词表 vdW mapping、原子写出和测试均未实现。
- 需要明确并实现 `[[SPEC]]`/`[SYS]`/`[ADV.DFTU]` 的大写名称与数字枚举输出。
- 不实现固定势任务、Wannier/PAO、完整科学校验或自动物理参数推断。

## 下一步

R1：实现配置生成、CLI、校验、测试，并尽可能用 ARES 准备流程验证生成配置。
