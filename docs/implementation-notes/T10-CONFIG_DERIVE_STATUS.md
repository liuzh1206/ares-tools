# T10-CONFIG_DERIVE 状态

- 任务：`T10-CONFIG_DERIVE`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`b04f050`
- 当前阶段：已完成（R2）；命令行入口已于 T25 移除
- 第一个未完成阶段：无
- 设计：[T10-CONFIG_DERIVE 设计](../architecture/T10_CONFIG_DERIVE.md)
- 测试矩阵：[T10-CONFIG_DERIVE 测试](../testing/T10-CONFIG_DERIVE_TESTING.md)
- 开放问题：[T10-CONFIG_DERIVE 开放问题](../open-questions/T10-CONFIG_DERIVE_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、源/目标任务规则、覆盖/片段/输出契约和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | `config derive`、覆盖/片段/警告/输出和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T02-VOCABULARY`：源回读、名称/枚举规范化和大写输出。
- `T09-CONFIG_INIT`：配置模型、路径和写出模式。
- `T03-STRUCTURES`：结构覆盖时重新校验物种映射。

## 当前范围与实际缺口

- 内部 `derive_config`/`build_derived_config`、任务分类、自包含覆盖、固定势约束、k 点/光学片段、警告和输出安全已实现。
- `config derive` CLI 和菜单入口已由 T25 移除；固定势任务改用 `nscf --task ...`。
- 不实现 Wannier 目标、完整科学校验或自动空带数推断；PAO 目标由 T23 扩展。

## 实现结果（R1）

- `config.derive_config`/`build_derived_config` 实现源回读、任务复制、`CALC`/`POTSRC`、
  SCF 源约束、自包含覆盖、固定势约束、`NBND` 规则、k 点/光学片段、未知字段警告、
  源 `[OUT]` 不继承、路径重写和输出保护。
- `--from` 省略时依次查找 `scf.toml`、`ares.toml`；输出默认 `<task>.toml`。
- 原 `config derive` CLI 覆盖/片段/默认路径/`--force`/stderr 警告实现保留为内部逻辑，CLI 入口已移除。
- 自包含目标允许 `relax` 等非 SCF 源派生 `scf`；固定势目标仍要求 SCF 源。
- 真实 T04 SCF 夹具派生 `bands`/`nscf`/`relax` 和 `relax→scf`，以及带源 `[OUT]` 的
  `optics`；5 份配置经 ARES `dump-input` 检查均退出 0。
- T10 内部目标测试：`tests/test_config_derive.py` `51 passed`；全量：`773 passed`。
- R0 提交：`a2f5555 docs(config): record T10 config derive design`。
- R1 提交：`c4ff019 feat(config): derive target configurations from ARES inputs`。

## 下一步

任务已关闭；下一任务为 `T11-CONFIG_CHECK`。

## 后续基础设置更新（2026-12-30）

- 派生目标补齐 `[SYS]`/`[ELEC]`/`[SYMMET]` 缺失字段和任务默认，写目标 `[OUT]` 基础；
  固定势目标移除源 `FORCES`/`STRESS`，`optics` 补 `[OPT]` 默认；PAO 目标不写 `[OUT]`，
  带 PAO 的 SCF/NSCF/relax/vc-relax 保留组装所需的 WFC/eigen（及 RHO）。
- T10 目标测试：`56 passed`；全量：`1152 passed`。
