# T24-PAO_PROPERTIES 设计

- 状态：已完成（R2）
- 后续更新：T41（2026-12-30）按 ARES2026 删除 `pao_mode`/`pao_output`，改为入口
  决定阶段；`properties` 不再写模式键。当前契约以 [T41-ARES_IO_SYNC](T41_ARES_IO_SYNC.md)
  为准。
- 任务：`T24-PAO_PROPERTIES`
- 依据：[任务拆分](TASKS.md)、[T23-PAO_PROJECTION](T23_PAO_PROJECTION.md)、
  ARES2026 `d9745854e`（2026-12-25）的 PAO 输入实现与 `docs/guides/PAO.md`
- 后续同步：[T27-PAO_STAGE_SYNC](T27_PAO_STAGE_SYNC.md) 更新了 2026-12-25 的 standalone
  阶段规则。
- 后续更新：T43（`T43-PAO_MINIMAL_INPUT`）把 `properties` 输出收敛为 `ares-pao` 的最小
  输入形态；当前契约以 [T43-PAO_MINIMAL_INPUT](T43_PAO_MINIMAL_INPUT.md) 为准。
- 范围：PAO 投影、U/V 迭代求解、PAO 性质计算三阶段的输入生成，以及独立 `ares-pao`
  性质输入
- 非目标：运行 ARES 或 `ares-pao`、解析/绘图 PAO 结果、在 T24 中执行 SCF/NSCF 投影或
  ACBN0/eACBN0 迭代；ARES 原生 optics 属于 T22

## 1. 三个阶段

1. **PAO projection**：从 SCF 输入生成 PAO 投影/模型输入。
2. **PAO U/V solve**：从 SCF 输入生成 ACBN0/eACBN0 的 U/V 迭代求解输入。
3. **PAO properties**：读取已有 PAO projection 输入，生成独立 `ares-pao` 的性质计算输入。
   该阶段必须依赖 projection 输入文件；不重新做投影。

用户可见名称统一为 `projection`、`uv`、`properties`；不使用 “file mode” 或把第三阶段
称为 “post-processing”。主程序 `ares` 不再兼容文件模式，投影之后的性质计算只由
`ares-pao` 承担。

## 2. CLI 与菜单入口

```text
arestools pao projection --from SCF.toml [直接投影选项] [-o pao_projection.toml]
arestools pao uv --from SCF.toml [直接投影与 U/V 选项] [-o pao_uv.toml]
arestools pao properties --from PROJECTION.toml [直接性质任务/参数] [-o pao_properties.toml]
```

三者都支持 `--force`。

- `projection` 和 `uv` 的 `--from` 必须是 SCF 输入。
- `properties` 的 `--from` 必须是可组装模型且未请求 `ares-pao` files 工作的输入；
  `calculation = "pao"` 或带 `[PAO]` 组装表的电子输入均可；输出不写模式键，并只保留
  `[control]` 的 calculation/prefix/outdir、`[pao]` 以及 `pao_bands` 需要的 line
  `[kpoints]`。
- PAO 设置使用直接选项；不提供 PAO 片段文件入口。
- `projection` 直接选项：`--pao-basis`、`--pao-threshold`、`--pao-shift`、
  `--pao-nspinor`、`--pao-interp`。
- `uv` 在投影选项之外增加 `--pao-acbn0`、`--pao-acbn0-max-iter`、`--pao-acbn0-tol`、
  `--pao-acbn0-mixing`、`--pao-acbn0-restart`、`--pao-acbn0-restart-dir`、`--pao-eacbn0`、
  `--pao-eacbn0-max-iter`、`--pao-eacbn0-tol`、`--pao-eacbn0-mixing`、
  `--pao-eacbn0-v-cutoff`、`--pao-eacbn0-v-init`、`--pao-eacbn0-pairs`、
  `--pao-hubbard-card`。
- `properties` 直接任务：`--pao-hk`、`--pao-z2pack`、`--pao-bands`、`--pao-dos`、
  `--pao-optics`、`--pao-transport`、`--pao-topology`、`--pao-band-occ`、
  `--pao-effective-mass`、`--pao-density`、`--pao-ipr`、`--pao-kappa`、`--pao-hall`、
  `--pao-mobility`、`--pao-emissivity`、`--pao-conductivity`。
- `properties` 直接参数包括 DOS/optics 网格与能窗、`--pao-adaptive`、JDOS smearing、
  温度/弛豫时间、transport 轴、topology 模式/平面/网格/路径/搜索盒、conductivity
  能窗、`--pao-fermi-surface`、`--pao-doping`、`--pao-wavefunction`、`--pao-pbands`、
  `--pao-atomic-proj` 和 `--pao-scattering`。
- `properties` 的能带 k 点使用 `--kpoints line`（配合 `--path`/`--path-file` 等直接
  k 点参数）或 line `[kpoints]` 片段文件；只在选中 `pao_bands` 时允许，显式值覆盖来源和
  快照。
- 选中的性质任务需要基础默认参数时，生成器在字段缺失时补入 ARES 默认值；显式来源值、
  命令行值和菜单值优先。默认值来源为 ARES2026 commit `feef85f2f` 的
  `crates/ares-io/src/config/pao.rs`（`PaoConfig::default`）：
  - `pao_dos`：`pao_dos_energy = [-10.0, 2.0, 1000.0]`、`pao_dos_delta = 0.01`；
  - `pao_optics` / `pao_emissivity`：`pao_optics_energy = [0.0, 10.0, 501.0]`、
    `pao_optics_eta_ev = 0.1`、`pao_optics_intrasmear_ev = 0.05`、
    `pao_optics_degauss_ev = 0.1`、`pao_jdos_smeartype = "gauss"`；
  - `pao_transport` / `pao_kappa` / `pao_hall` / `pao_mobility`：
    `pao_transport_energy = [-2.0, 2.0, 500.0]`、`pao_temperature_k = 300.0`、
    `pao_tau_fs = 10.0`；
  - `pao_conductivity`：`pao_conductivity_energy = [-10.0, 2.0, 1000.0]`、
    `pao_conductivity_delta_ev = 0.01`、`pao_temperature_k = 300.0`、`pao_tau_fs = 10.0`；
  - `pao_topology`：`pao_topology_mode = "berry"`、`pao_topology_plane = "xy"`、
    `pao_topology_search = [8, 8, 8]`、`pao_topology_k3 = 0.0`；
  - `pao_doping`：`pao_doping_energy = [-1.0, 1.0, 1000.0]`、`pao_temperature_k = 300.0`。
- ARES 默认值为 `None` 的字段（如 `pao_dos_grid`、`pao_optics_grid`、`pao_transport_t`、
  `pao_transport_mu`、`pao_topology_grid`、`pao_topology_path`、`pao_topology_nocc`）不自动
  写入，只在用户显式设置时出现。布尔任务开关不自动写 `false`。
- 这条规则与[总体设计](ARES_TOOLS_DESIGN.md#5-输入配置生成与修改)的功能默认值规则一致；
  PAO 性质默认值是该规则在 PAO 上的实现。
- 投影和 U/V 阶段的常用默认参数由 T23 的 `PAO_PROJECTION_DEFAULTS`/`PAO_ACBN0_DEFAULTS`/
  `PAO_EACBN0_DEFAULTS` 补齐；性质阶段使用 `PAO_PROPERTY_DEFAULTS`。
- 生成的 PAO 输入带字段注释；注释表在 `ares/input_comments.py`，枚举字段列出数值码含义。
- 生成的 PAO 输入使用带字段注释的 TOML 渲染；PAO 字段注释来自 ARES2026 `PaoConfig`
  的公开说明，由 `ares/input_comments.py` 提供。
- `properties` 不提供 `--program`；不再生成主程序 run 性质输入。
- 直接参数校验后统一以 ARES 大写名称、数字枚举和布尔写出。

`NSCF / PAO input generation` 菜单直接含三个状态化表单：PAO projection、PAO U/V solve、PAO
properties。projection/U/V 表单直接编辑投影和 ACBN0/eACBN0 设置；properties 表单按编号多选 16 个 ares-pao 性质任务，支持 `1 2 3` 和 `2 4-6` 形式，并提供
`Function parameters` 子菜单，按功能组设置全部直接性质参数（DOS、optics、transport、topology、
conductivity、fermi surface/doping 和任务文件）。每个参数提示显示 ARES 默认值；未设置时由
生成器补默认值，显式设置则覆盖。表单保留来源、设置、输出和覆盖，并打印等价多行命令；生成前
确认、预检 warning 和字段/摘要状态颜色沿用 T20 规则。PAO 不提供片段文件入口。
PAO 结果提取/绘图由 T37 提供独立的 `PAO results extraction / plotting` 一级入口，放在
DOS 处理下面。

## 3. 阶段约束

`projection`：

- 不允许 U/V 字段、PAO 性质任务，以及由独立 `ares-pao` 处理的 standalone
  post-processing（文件模式、`pao_sparse`、模型变换、`pao_adaptive`、
  `pao_position_dipoles`）。
- 最终 `[PAO]` 不写模式键，由运行入口选择组装阶段。

`uv`：

- 要求最终 `[PAO]` 开启 `pao_acbn0 = true` 或 `pao_eacbn0 = true`。
- 不允许 PAO 性质任务和 standalone post-processing 字段。
- 最终 `[PAO]` 不写模式键，由运行入口选择组装阶段。

`properties`：

- 来源必须是可组装模型的输入且不含 files 工作；已删除的 `pao_mode`/`pao_output`
  会明确报错。
- 最终 `files` 输入至少包含一项工作：PAO 性质任务、`pao_hrs_full_fft`、非默认模型变换
  或非默认 `pao_sparse`。
- 移除来源中的组装字段、U/V 迭代字段、restart 和 Hubbard-card；保留性质阶段需要的模型、
  sparse 和任务设置。
- 不生成 SCF/NSCF 任务；`[control]` 默认写 `calculation = "pao"`，但不写 `structure`、
  `[[SPEC]]`、`[system]`、`[electrons]`、`[output]` 等上下文块；这些由 `ares-pao` 从
  `<outdir>/<prefix>.input.toml` 快照继承。
- 输出不写 `pao_mode`；由运行 `ares-pao` 选择 files 阶段。

## 4. 路径与写入

- 来源 PAO 中的相对文件路径以来源文件目录为基准，写回时转换为相对输出文件目录的路径。
- 来源 `control.prefix` 保持；来源 `control.outdir` 以来源文件目录解析后，改写为相对输出
  文件目录的同一实际路径。来源缺省时使用 ARES 默认 prefix `ares` 和 outdir `./`。
- 输出不能覆盖来源输入、来源引用的输入或来源 `<outdir>/<prefix>.input.toml` 快照。
- 显式 k 点片段文件及直接 k 点参数引用的路径/结构文件同样不能被输出覆盖。
- 直接性质参数中的相对路径以当前工作目录为基准，再重定位到输出目录。
- 输出采用现有配置原子写入、拒绝静默覆盖和 `--force` 语义。

## 5. 测试与验收

- 词表：ARES2026 全部 PAO 字段别名、布尔路径、整数枚举和未知键行为。
- `projection`：SCF 来源、禁止 U/V/性质字段和 standalone post-processing、模型字段保留。
- `uv`：要求 U/V 字段、禁止性质字段和 standalone post-processing、ACBN0/eACBN0 参数写入。
- `properties`：读取可组装模型的输入；生成独立 `ares-pao` 输入且不写模式键；至少一个
  性质任务、模型变换、`pao_hrs_full_fft` 或 `pao_sparse`；直接任务/参数、路径重定位、
  拒绝主 program 选项；最小输出形态、outdir 重定位、line k 点和快照覆盖保护。
- 菜单：三个状态化表单、等价 argv、失败保留设置和输出默认值。
- 全量 pytest、ruff check、ruff format --check。
