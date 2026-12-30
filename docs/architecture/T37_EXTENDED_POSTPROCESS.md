# T37-EXTENDED_POSTPROCESS 设计

- 状态：R1–R4 已完成
- 任务：`T37-EXTENDED_POSTPROCESS`
- 依据：ARES2026 `d9745854e` 的
  `crates/ares-io/src/spectrum/optics.rs`、`docs/guides/LINEAR_OPTICS.md`、
  `crates/ares-pao/src/pao/output.rs`、`crates/ares-pao/src/pao/output/optics.rs`、
  `crates/ares-pao-cli/src/pao_spectrum/`；ARES-EPC `7907333` 的
  `docs/en/user/03_reference/outputs.md` 和 `utils/ares_epc_tools/`；EPC 结果契约已随
  T44 同步到 ARES-EPC `10eba0bd`（v1.0.0）的 `sc_tc` 格式
- 相关设计：[总体设计](ARES_TOOLS_DESIGN.md)第 7.5、7.6、8.3 节，
  [T35-WIDE_EXPORT](T35_WIDE_EXPORT.md)，[T36-ARTIFACT_LOOKUP](T36_ARTIFACT_LOOKUP.md)
- 范围：原生 ARES 光学结果的提取和绘图；`ares-pao` 文本结果的提取和部分绘图；
  ARES-EPC 文本/YAML 结果的提取和部分绘图
- 非目标：运行 ARES、`ares-pao` 或 `ares-epc`；重算物理量；读取 WFC、PAO 模型
  （`.pao.json`、`.pao.*.tb`、`.pao.hr.tb`、`.pao.sr.tb`、`.pao.hk.tb` 等）、
  EPC HDF5、`.log`；本任务不修改输入生成或配置功能

## 1. 能力拆分

| 模块 | 责任 | 依赖 |
| --- | --- | --- |
| `result-tables` | 表头/YAML frontmatter、列、行和单位的共享读取模型；`Dataset` 转换 | `core/schemas.py`、`results/_common.py`、T35/T36 |
| `native-optics` | `.optics.dat` schema 1 解析、筛选和绘图 | `result-tables`、T36 |
| `pao-results` | `ares-pao` 文本结果表解析、导出和谱图 | `result-tables`、T05/T06 的公开数据模型 |
| `epc-results` | ARES-EPC 文本表和 YAML 结果解析、导出和绘图 | `result-tables` |

构建顺序是 `result-tables` → `native-optics` → `pao-results` → `epc-results`。R1 实现
原生光学；R2 实现 PAO 文本结果；R3 实现 EPC 文本/YAML 结果；菜单入口留到 R4，不能
阻塞前三阶段。

原 `T07-EXTRACT_OPTICS` 和 `T08-PLOTTING` 中的光学部分按用户要求跳过；本任务的 R1
重新覆盖这两部分。原有能带/DOS 命令和行为不变。

## 2. 共同约束

- 所有新命令继续使用 `ares.artifacts.resolve_data_source`，不新增第二套目录扫描规则。
  定位失败时沿用 `ArtifactError`（退出码 4）；文件损坏或 schema 不支持使用
  `InputError`（退出码 3）。
- 结果文件只读。默认输出到 stdout，`-o FILE` 写文件，覆盖已有文件需要 `--force`；
  `--show` 只在用户明确请求时使用。绘图继续使用 `plotting/_common.py` 的后端和保存规则。
- 导出格式为 CSV/TSV/JSON，也支持带注释、空格分隔的 `.dat`（Origin 友好），复用
  `Dataset`、`ColumnSpec` 和 `core.export`。新结果家族本身已经是宽表，因此不增加
  `--wide`；`.dat` 与 CSV/TSV 一样直接写出当前宽表。
- 数值和元数据保持原样。不重算介电函数、DOS、声子频率、电声耦合常数或超导参数，
  不做平滑、缩放或单位改写。文件头中的单位写入列定义和 `Dataset` metadata。
- 不解析 `.log`。文件头缺少 schema、单位、列清单或出现无法识别的 schema 时明确失败。
- 文件头、列名和单位来自 ARES/ARES-EPC 的写入器；测试夹具使用真实输出或由这些写入器
  产生的输出。测试文档记录来源和生成方式。

## 3. 共享结果表

新增一个中立的 `TableResult`，包含：

- `family`：`ares`、`pao` 或 `epc`；
- `kind`：结果种类，例如 `optics`、`pao-dos`、`elph_alpha2f`；
- `schema`：文件头声明的 schema；
- `metadata`：表头中的标量、路径标签、温度和 broadening 等；
- `columns`：名称和单位；无法从文件头确定单位时保留 `None`，不猜；
- `rows`：按列排列的原始值。

`TableResult` 可以带一个只用于提取的通用表解析器；需要筛选、排序或作图的类型再由
各自模块转成领域数据模型。导出时转成现有 `Dataset`，保留 `schema`、`kind`、
`metadata`、`columns` 和 `rows`。

表头分三类：

1. 原生 ARES 文本头：`# ARES <kind> schema=N ...` 加 `# columns: ...`。原生光学和
   大多数 PAO 结果使用这一形式。
2. ARES-EPC 的 YAML frontmatter：由 `# ---` 包围的 YAML 1.2 子集，包含
   `format: ares-epc`、`artifact`、`schema_version`、`units`、`columns` 和可选的路径标签。
3. PAO 的特殊表：例如 `pao-pdos` schema 2 在列清单前有通道元数据；PAO bands/eigen/dos
   沿用现有的 ARES bands/eigen/dos schema。这些由专用适配器处理，不硬塞进通用表解析器。

YAML 和 frontmatter 使用只依赖标准库的受限读取器，覆盖 ARES-EPC 实际写出的 YAML 子集。
不为了读取这些文件增加 PyYAML 运行时依赖。

## 4. 原生光学

### 4.1 输入格式

`<prefix>.optics.dat` 为 schema 1 的 13 列表：

- `energy_ev`；
- `xx`、`yy`、`zz`、`xy`、`xz`、`yz` 六个分量的 `eps1`/`eps2`。

文件头提供 `energy_unit=eV`、`tensor_order=xx,yy,zz,xy,xz,yz`、
`momentum_unit=bohr^-1`、`normalization=cartesian`、`broadening_ha`/`broadening_ev`、
`nspin`、`num_bands`、`num_kpoints` 和静态复张量的实部/虚部。读取器校验这些声明和
13 列结构；缺少当前文件头或 tensor order 不一致时失败，不做 legacy 猜测。

### 4.2 CLI

```text
arestools optics extract --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                          [--file FILE] [--format csv|tsv|dat|json]
                          [-o|--output FILE] [--force]

arestools optics plot    --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                          [--file FILE] [--component all|xx|yy|zz|xy|xz|yz]
                          [--part real|imag|both]
                          [-o|--output IMAGE] [--force] [--show]
```

提取结果的默认格式是 CSV，默认写 stdout；`-o` 写文件。绘图默认输出 `optics.png`，
支持 PNG/PDF/SVG。每个 `(分量, 实/虚部)` 组合使用独立面板和独立纵轴：`--component all
--part both` 共 12 个分组面板；`--component` 指定一个分量时只画该分量的面板，
`--part real`/`imag` 只画对应部分。图中横轴是 eV；静态零频值保留在 metadata 和提取表里，
不额外绘制物理修正。绘图使用公共科研风格。

## 5. PAO 文本结果

### 5.1 支持范围

只读取 `ares-pao` 写出的结果表，不读取模型数据。包括：

- 谱和占据类：`.pao.bands.dat`、`.pao.bands.eigen.dat`、`.pao.dos.dat`、
  `.pao.pdos.dat`、`.pao.pdos.columns.tsv`、`.pao.pbands.dat`、`.pao.bocc.dat`；
- 光学和响应类：`.pao.eps.dat`、`.pao.sigma.dat`、`.pao.derived.dat`、
  `.pao.jdos.dat`、`.pao.emissivity.dat`、`.pao.emist.dat`；
- 输运和拓扑类：`.pao.transport.dat`、`.pao.sigma_dc.dat`、`.pao.hall.dat`、
  `.pao.nernst.dat`、`.pao.mobility.dat`、`.pao.berry.dat`、`.pao.chern.dat`、
  `.pao.wilson.dat`、`.pao.weyl.dat`、`.pao.hall.ac.dat`、`.pao.polarization.dat`；
- 其他带 `# ARES pao-*` 表头和 `# columns:` 的结果表，以及带参数后缀的
  `.pao.cond_<a><b>_<spin>.dat`、`.pao.linresp.<label>.dat`。

排除 `.pao.json`、`.pao.*.tb`、`.pao.tb`、`.pao.hr.dat`、`.pao.real-space`
这类模型/基组表。它们不参与后处理，也不能用结果命令导出。

PAO 的 `.pao.bands.dat`、`.pao.bands.eigen.dat` 和 `.pao.dos.dat` 沿用现有 ARES
bands/eigen/dos 数据模型；复用现有解析器，但仍通过新的 `pao` 命令入口和定位规则读取。
`.pao.pdos.dat` 使用 `pao-pdos` schema 2，需要单独解析通道元数据和 manifest。
ARES2026 的 manifest 列头是 tab 分隔的 `# column\t...`；读取器按空白切分，并兼容旧
空格写法。

### 5.2 CLI

```text
arestools pao extract --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                      [--file FILE] [--kind KIND ...] [--format csv|tsv|dat|json]
                      [-o|--output FILE] [--force]

arestools pao plot    --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                      [--file FILE] [--kind KIND ...] [-o|--output IMAGE]
                      [--component all|xx|yy|zz|xy|xz|yz]
                      [--part real|imag|both]
                      [--yscale linear|log|symlog] [--linthresh VALUE]
                      [--force] [--show]
```

`--file` 时必须能从文件头识别结果种类；`--kind` 可省略。目录定位时如果输入配置存在，
未给 `--kind` 可由输入启用的 PAO 结果推导；否则仍要求 `--kind`。kind 注册表给出
`<prefix>.pao.<suffix>` 规范文件名；带参数的 kind 使用明确后缀，不接受模糊猜测。
`--kind` 可重复，多个结果按 T42 的每 kind 文件规则写出。多个 prefix 同时匹配时沿用
T36 的报错和 `--prefix` 消歧规则。
`eps`/`sigma` 的 `--yscale` 默认 `linear`；`log` 只在所选面板数据全为正时允许，`symlog`
用于过零或负值数据，默认 `linthresh=0.1`。该比例只作用于 `eps`/`sigma` 面板，其他
kind 仍按 `linear` 绘制；菜单在对应选择器中提供同名设置。

`pao plot` 现在覆盖 23 个已注册 PAO 结果类型（`pdos-manifest` 只提取）。
`bands`/`bands-eigen` 使用现有能带绘图规则，`dos` 使用总 DOS 规则，`eps` 使用 PAO
自己的分量/实虚部规则；`eps`/`sigma` 的每个张量分量和实/虚部按 `(分量, 部分)` 独立分
面板、各自独立纵轴；
PDOS、投影带/占据、光谱、输运、拓扑和响应类型分别由
`plotting/pao.py` 按类型绘制。`bands`/`dos`/`eps` 由 T39 迁入 PAO 绘图入口，
`plotting/optics.py` 不再接收 `PaoEpsData`。`cond_*`/`linresp.*` 通过文件头识别且要求
`--file`，不在目录查找里猜参数化文件名。

## 6. EPC 文本/YAML 结果

### 6.1 输入格式

ARES-EPC 的结果分布在固定文件名中，没有 ARES 的 prefix/report 体系：

- 声子：`phonon_spectrum.dat`、`phonon_spectrum_connected.dat`、`phonon_dos.dat`、
  `phonon_dos_projected.dat`、`phonon_thermal.yaml`；
- 电声耦合：`elph_alpha2f.dat`、`elph_total_lambda.yaml`、
  `elph_phonon_mode_coupling.dat`、`elph_electron_self_energy.dat`；
- 超导：`sc_mad_tc.yaml`、`sc_mcmillan_tc.yaml`、`sc_eliashberg_tc.yaml`、
  `sc_eliashberg_tc_search.dat`、`sc_eliashberg_gap_t.dat`。ARES-EPC v1.0.0 起前两个文件
  都写 `artifact: sc_tc`，用顶层 `method`（`MAD` / `McMillan`）区分；`detect_kind` 据此
  返回 `sc-mad` 或 `sc-mcmillan`。旧版 `sc_mad_tc`/`sc_mcmillan_tc` artifact 标记不再
  兼容。

`.dat` 文件使用 `# ---` 包围的 YAML frontmatter；YAML 文件顶层提供 `format`、
`artifact`、`schema_version`、`units`，表格文件还提供 `columns`。读取器校验
`format: ares-epc`、artifact 和 schema_version，按 frontmatter/`units` 还原单位。
`phonon_spectrum.dat` 的 `path_labels`/`path_counts` 用于横轴高对称点和路径分段；
`phonon_dos_projected.dat` 的元素和原子列来自 frontmatter 的 `elements`/`atoms`。

### 6.2 CLI

```text
arestools epc extract --dir RUN [--kind KIND ...] [--file FILE] [--config FILE]
                      [--format csv|tsv|dat|json] [-o|--output FILE] [--force]
arestools epc plot    --dir RUN [--kind KIND ...] [--file FILE] [--config FILE]
                      [-o|--output IMAGE] [--force] [--show]
```

`--kind` 可重复，是固定的 artifact 名，例如 `phonon-spectrum`、`phonon-dos`、
`phonon-thermal`、`alpha2f`、`total-lambda`、`mode-coupling`、
`electron-self-energy`、`sc-mad`、`sc-mcmillan`、`sc-eliashberg`、
`sc-eliashberg-search`、`sc-eliashberg-gap`。有 `--file` 时可以从 frontmatter 的
`artifact` 识别 kind；没有 `--file` 时按 kind 在 `--dir` 中找对应固定文件名。
`--config` 读取 ARES-EPC 控制输入，在未给 `--kind` 时推导可用 kind（`calcType`、
`calcRun`、功能开关和方法）。多 kind 时 `-o` 是输出目录，每 kind 一个文件。
EPC 命令不使用 prefix、ARES 报告或 outdir prefix 搜索；找不到文件仍是
`ArtifactError`，`--file` 仍是显式兜底。

提取时把 YAML 的 `entries`/`fermi_dos` 等序列展开成表：

- `phonon_thermal` 按温度展开自由能、熵和热容，ZPE 保留在 metadata；
- `elph_total_lambda` 按 broadening 合并 `fermi_dos` 和 `entries`；
- `sc_*` 按每个 smearing/temperature 条目展开；
- `elph_alpha2f`、`phonon_spectrum` 等直接导出文件中的表。

全部 14 个注册类型都可绘图：phonon spectrum/dos（含 connected/projected）、
phonon thermal、alpha2f、total lambda、mode coupling、electron self-energy、
MAD/McMillan Tc、Eliashberg Tc/search/gap。表格类型使用 `plot_epc_table`；
`phonon_spectrum_connected` 和 `phonon_dos_projected` 复用对应读者并保留
投影列。声子色散图的所有模式使用同一种黑色线条，纵轴只保留数值标签、不画刻度线。
超导 Tc 文件保留一维 Tc 视图，搜索轨迹画 eta(T)，gap 扫描画 Δ0(T)。

## 7. 菜单、依赖和实现边界

- 用户确认 optics/PAO 结果是 ARES 自身结果，不放在 `ARES-EPC results` 下。PAO 结果提取/
  绘图是 `PAO results extraction / plotting` 一级入口（第 7 项，放在 DOS 处理下面）；
  PAO 输入生成直接位于 `NSCF / PAO input generation` 菜单。Optics 与
  Bands/DOS 并列。`ARES-EPC results` 目前只保留 EPC 结果提取和绘图。
- Optics/PAO 结果先解析输入配置的 outdir/prefix，再按规范文件名查找；菜单沿用
  `detect_data_prefix` 自动填 Prefix。EPC 继续使用固定文件名和 `ARES-EPC results` 入口。
- 结果菜单读取输入配置后只列出输入启用的受支持 kind，用数字/范围/名称多选（T42）；
  ARES-EPC 结果表单提供 EPC input file 字段并在未给 kind 时从控制输入推导。输入缺失时
  保持原有手工选择，输入存在但无效时显示错误并保留草稿。
- ARES-EPC 控制输入生成由 T38 单独提供顶层 `ARES-EPC input generation` 入口，不属于结果
  菜单，见 [T38-EPC_INPUT](T38_EPC_INPUT.md)。
- 新增模块放在 `results/pao.py`、`results/epc.py`、`plotting/pao.py`、
  `plotting/epc.py`；`results/optics.py` 和 `plotting/optics.py` 由现有空壳补齐。
  共享表头解析放在 `results/_common.py`，不放进 `cli` 或 `plotting`。
- 不增加运行时依赖；YAML 子集读取器使用标准库。EPC HDF5、PAO 模型和 WFC 仍交给
  `ares-epc-tools`/ARES 自身处理。
- 实现后更新 `AGENTS.md` 第 8 条和 `DEVELOPMENT.md`，把“EPC 固定文件名结果”纳入
  同一个输入定位规则。
- 不改变 T35 的 `.dat`/自旋拆分规则，也不改变 T36 对能带/DOS 的定位和 `--file` 语义。

## 8. 验收与测试

- R1：真实 `.optics.dat` fixture、13 列和表头校验、静态值/单位保留、CSV/TSV/JSON/`.dat`
  输出、按 `(分量, 实/虚部)` 分面板的 `--component`/`--part` 绘图、T36 定位和 `--file` 兜底。
- R2：PAO 代表结果表（bands、DOS、PDOS、eps、一项输运/拓扑表）解析和导出；
  PDOS 通道元数据；schema 负例；PAO 文件自动识别和 kind/prefix 定位；bands/DOS/eps
  绘图；T39 补齐其余 PAO 类型。
- R3：真实 EPC frontmatter/YAML 样例；`phonon_spectrum`/`phonon_dos`/`phonon_thermal`/
  `alpha2f`/`elph_total_lambda` 解析和导出；路径标签、单位、多 broadening 块；固定
  文件名定位和 `--file`；类型化绘图。
- 所有阶段：非 TTY、退出码、stdout 纯净性、覆盖保护和全量 pytest/ruff。
- 测试夹具来源和生成命令记录在 `docs/testing/T37-EXTENDED_POSTPROCESS_TESTING.md`。

## 9. 明确推迟

- PAO 的完整 PDOS 通道绘图、输运/拓扑/响应图、参数化 `cond_*`/`linresp_*` 的绘图；
- EPC HDF5（force constants、dynamical matrix、eigenvectors、elph matrix、Eliashberg
  Matsubara）和 PAO 模型/基组表；
- EPC 的完整超导绘图、Eliashberg 温度扫描图；
- 在新结果家族上增加 `.dat` 输出或 `--wide`；
- 菜单入口。
