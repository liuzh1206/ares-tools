# T09-CONFIG_INIT 状态

- 任务：`T09-CONFIG_INIT`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`27a6a75`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T09-CONFIG_INIT 设计](../architecture/T09_CONFIG_INIT.md)
- 测试矩阵：[T09-CONFIG_INIT 测试](../testing/T09-CONFIG_INIT_TESTING.md)
- 开放问题：[T09-CONFIG_INIT 开放问题](../open-questions/T09-CONFIG_INIT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、CLI、生成/路径/安全契约和测试计划 | `main` 基线 | 设计冻结 | 已完成（用户已确认设置范围） |
| R1 | `config init`、配置生成、校验、测试和真实使用验证 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T01-CLI_BASELINE`：公共 CLI、异常层级和退出码。
- `T02-VOCABULARY`：ARES 名称/枚举读写；T09 需要补充 vdW recipe 映射。
- `T03-STRUCTURES`：`ares.cell` 结构读取和物种/原子信息。
- 后续消费方：`T10-CONFIG_DERIVE`。

## 用户已确认

- 自旋：`--nspin 1|2|4`、`--lspinorb`、`--starting-magnetization`、`--spin-angle`。
- DFT+U/V：物种级和原子级 Hubbard、`--v-pairs`、`--dftu-formulation`、
  `--dftu-projector`。
- vdW：未指定时默认不写 `VDWCORR`；可选 D3/D3M recipe；不支持 D2 的逐物种 C6/半径参数。
- 赝势：未给 `--species` 时按结构物种标签默认 `<LABEL>.upf`；`--pseudo-dir` 默认 `.`；
  不检查赝势文件是否存在。
- k 点：`--kpoints FILE|MODE` 必填；可直接给模式及采样参数，也可给片段；不提供 Gamma 或其他默认 k 点。
- 注释：生成字段带英文行尾注释，注释表集中维护；可选字段只在出现时注释，`#` 尽量对齐。
- 结构：未给 `--structure` 时默认当前目录 `ares.cell`；显式给 `--outdir` 时从该目录的
  `<prefix>.final.cell` 或 `final.cell` 取最终结构；多个候选需 `--prefix`/`--structure`。
- hybrid：只通过 `--input-dft`/`--xc-backend` 设置；不暴露 `[ADV.EXX]` 高级参数。
- 输出：默认 `<task>.toml`（T30 后）；覆盖需 `--force`；`STRUCT`/`PPDIR` 路径相对输出 TOML。

## 后续模板补强（2026-12-24）

- 按用户要求补充基础模板：所有任务写 `ELEC` 基础参数；`relax`/`vc-relax`
  写 `ION`，`vc-relax` 写 `LATT`；`[OUT]` 写任务相关基础控制；默认不写 vdW 字段。
- 默认写入 `CONV`/`MAXSCF`/`BETA`、`IONDYN`/`NSTEP`/`ETOTTHR`/`FTHR`、
  `CELLDYN`/`PRESS`/`CTHR`/`CELLDOF` 以及 `SAVEWFC`/`SAVERHO`/`SAVEEIG`/`TRAJ`；
  `md` 的 `[OUT]` 显式关闭基础输出。
- T09 当前目标测试：`102 passed`；全量：`746 passed`。

## 当前范围与实际缺口

- `config init`、配置文档构建、词表 vdW mapping、原子写出和测试已实现。
- 已实现 `[[SPEC]]`/`[SYS]`/`[ADV.DFTU]`/`[SYMMET]` 的大写名称与数字枚举输出。
- 不实现固定势任务、Wannier/PAO、完整科学校验或自动物理参数推断。

## 实现结果（R1）

- `vocabulary` 增加 `VDW_RECIPE_CODES`/`vdw_recipe_code`、D3/D3M init recipe 列表、
  `INPUT_DFT_LIBXC_ONLY`/`INPUT_DFT_HYBRID`。
- `config.build_init_config`/`write_init_config` 实现结构读取、物种映射、相对路径、任务
  `CALC`、默认/覆盖 `PREFIX`/`OUTDIR`、自旋/SOC/磁化、XC/hybrid、D3/D3M vdW、DFT+U/V、
  `VPAIRS`、cutoff/FFT、原子写和源输入保护。
- `config init` CLI 实现全部选项、默认 `<task>.toml`、`--force`、md 可见警告。
- hybrid 自动写 `[SYMMET] SYMM = false`，使默认 Gamma 配置可被 ARES 解析检查。
- 真实 T03 `ares.cell` 生成配置经 ARES `dump-input` 解析检查通过；未运行完整 SCF。
- T09 目标测试：`81 passed`；全量：`413 passed`。
- R0 提交：`ef326c3 docs(config): record T09 config init design and settings`。
- 默认 vdW 设计修订：`97a192a docs(config): default vdW correction to none`。
- R1 提交：`ed3f017 feat(config): initialize self-contained ARES configurations`。

## 下一步

任务已关闭；下一任务为 `T10-CONFIG_DERIVE`。

## 后续基础设置更新（2026-12-30）

- 所有任务默认写 `[SYS]` 基础字段（`ECUT`/`ERHO`/`NBND`/`OCC`/`SMEAR`/`DEGAUSS`）和
  `[SYMMET]`（非 hybrid 为 `SYMM = true`，hybrid 为 false）；SCF/relax/vc-relax 写
  `FORCES`/`STRESS = true`。
- T09 目标测试：`106 passed`；全量：`1151 passed`。
