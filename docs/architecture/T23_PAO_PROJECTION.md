# T23-PAO_PROJECTION 设计

- 状态：已完成（R2）
- 任务：`T23-PAO_PROJECTION`
- 依据：[任务拆分](TASKS.md)、[T10-CONFIG_DERIVE](T10_CONFIG_DERIVE.md)、
  ARES `[PAO]` 输入规范
- 范围：主 `ares` 程序的 PAO 投影/模型组装和 ACBN0/EACBN0 迭代求 U/V 的输入生成
- 非目标：PAO 性质计算（包括 `pao_optics`、transport、DOS/H(k) 等）和独立 `ares-pao`
  性质输入（由 T24 单独实现）、运行 ARES、读取/绘制 PAO 结果；ARES 原生 optics 是 T22，
  与 PAO optics 不同

## 1. 目标

在主程序已有的 SCF/NSCF 流程上生成 PAO 输入：

1. `pao projection` / `pao uv`：从匹配 SCF 生成主程序 PAO 模型输入，
   `CALC = 10`，`[PAO] pao_mode = "run"`；只做投影/模型组装，不做 PAO 性质计算。
   T27 之后，projection/U-V 还拒绝 standalone post-processing（`pao_mode = files`、
   `pao_sparse`、模型变换、`pao_adaptive`、`pao_position_dipoles`）。
2. `nscf --task nscf --kpoints ... --attach-pao`：在 NSCF 输入中附加 `[PAO] pao_mode = "run"`，
   NSCF 完成后由主程序组装；任意 `--pao-*` 选项也隐含附加该块。
3. 直接设置 PAO 投影参数和 ACBN0/EACBN0 U/V 参数，不必手写 TOML。

## 2. 输入字段与词表

`ares/vocabulary.py` 增加 `[PAO]` 作用域、所需名称、枚举和布尔路径。生成 TOML 使用 ARES
大写别名：

| 项目 | ARES 大写 | 规范名 | 说明 |
| --- | --- | --- | --- |
| 模式 | `PAOMOD` | `pao_mode` | `off`/`run`/`files`；T23 只生成 `run` |
| 基组 | `PAOBAS` | `pao_basis` | `auto`/`upf`/`generated` |
| 阈值 | `PAOPTH` | `pao_threshold` | 0–1 |
| shift | `PAOSHF` | `pao_shift` | `projector`/`overlap`/`none` |
| spinor | `PAONSP` | `pao_nspinor` | 1/2 |
| 插值 | `PAOINT` | `pao_interp` | 布尔 |
| 输出 | `PAOOUT` | `pao_output` | 输出子目录 |
| ACBN0 | `PAOACB`、`PAOABI`、`PAOABT`、`PAOABM` | `pao_acbn0`、`pao_acbn0_max_iter`、`pao_acbn0_tol`、`pao_acbn0_mixing` | U 迭代 |
| restart | `PAORST`、`PAORDI` | `pao_acbn0_restart`、`pao_acbn0_restart_dir` | `off`/`save`/`load` |
| eACBN0 | `PAOEAC`、`PAOEMI`、`PAOETL`、`PAOEMX`、`PAOVCT`、`PAOVIN`、`PAOVPR` | `pao_eacbn0`、`pao_eacbn0_max_iter`、`pao_eacbn0_tol`、`pao_eacbn0_mixing`、`pao_eacbn0_v_cutoff`、`pao_eacbn0_v_init`、`pao_eacbn0_pairs` | U/V 联合迭代 |
| 卡片 | `PAOHCD` | `pao_hubbard_card` | 布尔 |

- `pao_eacbn0=true` 必须同时 `pao_acbn0=true`，并给出 `pao_eacbn0_pairs` 或
  `pao_eacbn0_v_cutoff > 0`。
- 直接参数的 tol/mixing 与 `pao_acbn0_tol`/`pao_eacbn0_tol` 按 ARES 输入单位原样写入，
  不做 eV/Ha 自动换算；范围按 ARES 的 (0,1] 等基本约束校验。
- 投影和 U/V 输入补齐常用基础参数（仅在字段缺失时，显式值优先），来源为 ARES2026
  commit `d9745854e` 的 `PaoConfig::default`：
  - projection/uv：`pao_basis = "auto"`、`pao_threshold = 0.95`、
    `pao_shift = "overlap"`、`pao_nspinor = 1`；
  - uv 且 `pao_acbn0 = true`：`pao_acbn0_max_iter = 1`、
    `pao_acbn0_tol = 0.0003674932217565499`、`pao_acbn0_mixing = 1.0`；
  - uv 且 `pao_eacbn0 = true`：`pao_eacbn0_max_iter = 50`、
    `pao_eacbn0_tol = 0.0003674932217565499`、`pao_eacbn0_mixing = 1.0`、
    `pao_eacbn0_v_cutoff = 0.0`、`pao_eacbn0_v_init = 0.0003674932217565499`。
  - `nscf --attach-pao` 不补这些投影默认值；它只附上 `pao_mode = "run"`。
- 生成的 PAO 输入使用带字段注释的 TOML 渲染；枚举字段在注释中写明数值码含义。

## 3. 来源与输出约束

- `--task pao` 的源必须是 SCF；PAO 目标不覆盖结构、赝势、XC、nspin、cutoff、FFT 等源态参数。
- `--task pao` 不接受 `--kpoints` 覆盖（直接 k 点或片段）：PAO 模型继续使用源 SCF 的 k 点。
- `--task nscf --attach-pao` 仍使用 NSCF 的 k 点输入；源必须是 SCF。
- 源 `control.disk_io = "none"` 时拒绝 PAO/附加 PAO 的 NSCF。
- `--task pao` 的源 `[OUT]` 若显式 `save_wfc=false` 或 `save_eigen=false`，拒绝并提示
  先保留 SCF 波函数和本征值。NSCF 附加路径由 ARES 自动保存本次 WFC/本征值，不继承源
  `[OUT]` 禁用。
- 输出不继承源 `[OUT]`，不写入 `SAVEEIG`/`SAVEWFC` 等源输出开关。
- 直接参数中的 `pao_eacbn0_pairs` 按输出 TOML 目录重写相对路径；`pao_acbn0_restart_dir`
  按输入/输出路径语义保留为显式路径。`pao_output` 保持 ARES 子目录字符串。

## 4. CLI 与菜单

- `pao projection`、`pao uv` 和 `nscf --attach-pao` 提供：
  - `--pao-basis`、`--pao-threshold`、`--pao-shift`、`--pao-nspinor`
  - `--pao-interp`
  - `--pao-output`
  - `--pao-acbn0`、`--pao-acbn0-max-iter`、`--pao-acbn0-tol`、`--pao-acbn0-mixing`
  - `--pao-acbn0-restart`、`--pao-acbn0-restart-dir`
  - `--pao-eacbn0`、`--pao-eacbn0-max-iter`、`--pao-eacbn0-tol`、`--pao-eacbn0-mixing`
  - `--pao-eacbn0-v-cutoff`、`--pao-eacbn0-v-init`、`--pao-eacbn0-pairs`
  - `--pao-hubbard-card`
  - `--nbnd N`（projection/U/V 目标和 `nscf --attach-pao` 均可显式设置目标 NBND）
  - `--attach-pao`（用于 `--task nscf`；任意 `--pao-*` 也隐含附加）
- 非 `pao`/附加 PAO 的 NSCF 目标拒绝所有 PAO 相关选项。
- `NSCF / PAO input generation` 菜单直接提供 projection/U/V 设置；nscf 任务提供
  Attach PAO 设置。projection/U/V 表单也提供可选 NBND 字段。最终打印等价命令行并调用同一个
  CLI；生成前确认和 warning 预检、字段/摘要状态颜色沿用 T20 规则。

## 5. 测试与验收

- 词表：`[PAO]`/`PAO` 名称、布尔和枚举规范化；未知字段告警行为保持。
- SCF→PAO：`CALC=10`、`PAOTSRC` 来源约束、`PAOMOD=1`、源态参数保留、无 k 点覆盖。
- NSCF→PAO：附加块、k 点要求、不产生 `pao` 计算任务、不继承输出开关。
- U/V：ACBN0/EACBN0 参数、restart、pair/cutoff、eACBN0 前置约束和范围校验。
- 拒绝：非 SCF 来源、`disk_io=none`、源显式禁用 WFC/eigen、非法任务组合。
- 菜单等价 argv 和全量质量门。
- T24 的 PAO 性质计算和独立 `ares-pao` 输入由 T24 单独实现；主程序不承担投影之后的性质计算。
- T27 进一步同步 ARES2026 的 standalone 判定；见
  [T27-PAO_STAGE_SYNC](T27_PAO_STAGE_SYNC.md)。
