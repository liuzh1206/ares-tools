# T08-PLOTTING 设计

- 状态：已完成（R2；能带/DOS，光学按用户要求暂缓）
- 任务：`T08-PLOTTING`
- 后续轴规则更新：`T32-PLOT_AXES` 调整能带/DOS 坐标轴和自旋布局；见该任务设计。
- 后续依赖决定：ASE 与 matplotlib 已改为基础依赖，不再提供 `plot`/`kpath` extra；本文
  关于 optional extra 和退出码 6 的描述只保留为当时设计记录。见 OQ-07。
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 8 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 8.3 节、[源码架构](SOURCE_ARCHITECTURE.md)、
  [任务拆分](TASKS.md)
- 范围：`src/ares_tools/plotting/_common.py`、`plotting/bands.py`、`plotting/dos.py`、
  `plotting/__init__.py`、`core/fs.py` 的原子字节写入、`bands plot`/`dos plot` 子命令和绘图测试
- 用户决定：跳过 `T07-EXTRACT_OPTICS`；本轮 `T08` 只实现能带和 DOS/PDOS 绘图，光学提取和
  光学绘图暂缓。`plotting/optics.py` 不在本轮实现或验收范围内。
- 非目标：重新计算/平滑/平移数据、读取原始 ARES 文件、投影能带 `.bands.proj.dat`、光学图、
  交互式 GUI、改变导出数据或单位

## 1. 目标

实现只消费 M2 数据模型的绘图层：

- `bands plot` 消费 `BandData` 或 `EigenData`，生成能带图。
- `dos plot` 消费 `DosData` 或 `PdosData`，生成总 DOS 或 PDOS 图。
- 默认无显示环境使用 Agg，只保存文件；`--show` 才尝试显示。
- matplotlib 是基础依赖，只在绘图入口按需导入。
- 输出图片路径、格式、覆盖和源输入保护明确；绘图不修改数据模型。

## 2. 公共绘图行为

- `matplotlib` 不在 `plotting` 模块导入时导入；只在绘图函数入口按需导入。
- 无显示环境（例如 Linux 无 `DISPLAY`/`WAYLAND_DISPLAY`）使用 `Agg`；默认不弹窗。
  `--show` 在无显示环境下不弹窗，仍保存文件；在有显示环境且用户显式请求时调用显示。
- 默认只保存文件，不自动显示；`--show` 不改变默认保存行为。
- 输出路径：
  - `bands plot` 默认 `bands.png`；`dos plot` 默认 `dos.png`，相对当前工作目录解析；
  - `-o/--output` 指定路径；无后缀时追加 `.png`；
  - 支持 `.png`、`.pdf`、`.svg`；
  - 不支持的后缀报 `InputError`（退出码 3）；`-o -` 报 `UsageError`（退出码 2），
    图片不写 stdout。
- 已存在输出文件默认拒绝覆盖；只有显式 `--force` 才替换普通文件。文件写入使用
  `core.fs.write_bytes` 的原子替换；不自动创建父目录。
- 输出解析为当前选中的输入产物本身时拒绝写入（即使有 `--force`），退出码 5。
- 绘图函数只读数据模型；不写回 `.dat`、不改变单位、不做平滑/缩放/物理修正。
- 调用方使用 `--outdir` 时只影响运行上下文解析；不改变显式图片路径的解析规则。
- 所有图在保存前应用统一科研风格（`plotting/_common.py` 的 `apply_scientific_style`）：
  白底、四边向内刻度、主/次刻度、衬线字体（DejaVu Serif，数学公式保存期用 STIX 渲染且
  不污染全局 rcParams）、无网格、无图例边框、统一科研配色、默认 300 dpi（可用 `--dpi`
  覆盖）并以 tight bbox 保存；支持 `--figsize WIDTH HEIGHT` 和 `--title TEXT`；不修改
  matplotlib 全局 rcParams。能带图和声子色散图已恢复向内纵轴主/次刻度线。

## 3. 能带图

- 数据来源：通过 T04/T05 的报告产物选择，优先实际存在的 `bands`，否则 `eigen`；不扫描
  目录，不读取 `--file`（本轮不增加该选项）。
- 横轴：
  - `BandData`：使用 `path_coordinate` 作为节点位置，横轴范围为 `0` 到最大
    `path_coordinate`；带标签的节点作为横轴刻度标签，空标签节点不写文字；
  - `EigenData`：`k_index`（1-based k 点索引）。
- 纵轴：有 Fermi 能时使用 `eigenvalue_ev - E_F`（eV），标题为 `$E - E_{\mathrm{F}}$ (eV)`；没有
  Fermi 能时使用绝对 `eigenvalue_ev`，标题为 `Energy (eV)`。保留向内主/次刻度线。
- 可选能量窗口（T33）：`--energy-window MIN MAX`，默认不设置；只设置纵轴显示范围，不删除
  数据行；有 Fermi 能时窗口按 `E - E_F` 解释，否则按绝对能量解释。
- 自旋：
  - 标量数据单轴；
  - 含 spin 1/2 的数据仍画在同一个坐标轴（一张图）中，spin 1 黑色、spin 2 红色，
    共享纵轴和同一个标量 Fermi 平移。
- 高对称点：`BandData.nodes` 的 `k_index` 映射到对应 `path_coordinate` 画竖直线；
  标签来自节点 `label`（`G`/`Gamma` 渲染为 `$\Gamma$`），空标签不写文字；标签直接作为
  横轴刻度，不再在顶部重复显示。`EigenData` 没有节点和路径坐标，不画节点线。
- Fermi 参考线（T34 统一使用标量值）：有值时画在平移后的 0 处：
  - `bands plot` 优先使用 JSON 报告 `summary.fermi_energy_ha`；独立 `plot_bands` 可用
    显式标量覆盖，否则用数据标量，bands 文件没有标量字段时取 up/down 平均；
  - `EigenData`：标量优先 `fermi_energy_ev`，否则 `fermi_energy_ha`；
  - ARES 只提供 Ha 的 Fermi 值时，按标准 Hartree-to-eV 常量 `27.211386245988` 转换后
    画线；能带值始终使用文件已有 eV 列。
- 颜色/图例：能带图不强制图例；单自旋通道使用黑色线条，自旋极化时 spin 1 使用黑色、
  spin 2 使用红色，两条自旋通道画在同一坐标轴内，不按每条能带换色；不自作主张重排
  k 路径或能带；线宽和线型由能带数据决定，公共科研风格统一设置坐标轴、字体和保存质量。
- 纵轴标签明确标注单位：`$E - E_{\mathrm{F}}$ (eV)` 或 `Energy (eV)`；`BandData` 横轴只用高对称点
  刻度标签，`EigenData` 保留 `k index`。

## 4. DOS/PDOS 图

- 数据来源：通过 T04/T06 的报告产物选择：
  - `--kind total`（默认）选择 `dos` 产物；
  - `--kind pdos` 选择 `pdos` 产物；
  - 不读取能带/投影能带产物。输入定位已由 T36 改为统一 resolver；`--file` 和 outdir
    搜索由 T36 补充。
- 横轴：有标量 Fermi 能时平移为 `$E - E_{\mathrm{F}}$ (eV)`，纵轴：`states/eV`；无 Fermi 能时
  横轴为绝对 `Energy (eV)`。
- 总 DOS：
  - 标量：单轴画 `dos_states_per_ev`；
  - 自旋：单轴画 `dos_up_states_per_ev` 为正值、`dos_down_states_per_ev` 为负值，纵轴
    以 0 为中心；不额外画总 DOS 曲线。
- PDOS：
  - 所有通道以独立曲线绘制，不额外画 `total_states_per_ev` 汇总曲线；
  - 通道图例使用输入 `label` 加 `channel N`（`label` 缺失时用 `channel N`），以区分重复的
    轨道标签；
  - 标量 PDOS 单轴，纵轴从 0 开始；自旋 PDOS 在所有通道都有 `s_z` 时单轴显示全部通道，
    Spin up 为正值、Spin down 为负值，纵轴以 0 为中心，图例说明自旋符号；若存在无
    `s_z` 的通道，则单轴显示全部通道并保留标签；
  - 通道曲线顺序保持输入通道顺序。
- Fermi 参考线（竖直虚线）：
  - 总 DOS/PDOS 统一优先标量 `target_fermi_energy_ev`，否则 `source_fermi_energy_ev`；
  - 不再使用 `target_fermi_up_ev`/`target_fermi_down_ev`；每张图只画一条参考线，平移后位于 `0`；
  - 缺失标量 target/source Fermi 时不画 Fermi 线。
- 能量窗：`--energy-window MIN MAX [--energy-unit ha|ev]`：
  - 单位缺省为 `ev`（仍支持显式 `ha|ev`）；窗口按显示坐标（有 Fermi 能时相对 `E - E_F`，否则绝对能量）闭区间解释；
  - 只给单位不给窗口为 `UsageError`（退出码 2）；
  - 窗内没有数据为 `InputError`（退出码 3）；
  - 通过 `xlim` 控制显示范围，不删除数据行；未指定窗口时显示全部行。
- 不进行 DOS 重算、展宽、平滑或归一化；仅按自旋正负布局显示数据。

## 5. CLI

```text
arestools bands plot --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                     [-o|--output IMAGE] [--force] [--show]

arestools dos plot --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                   [--kind total|pdos]
                   [--energy-window MIN MAX --energy-unit ha|ev]
                   [-o|--output IMAGE] [--force] [--show]
```

- 两个命令都通过 `inspect_run` 解析运行上下文和报告；报告/配置仍是必需输入。
- `bands plot` 默认产物优先级为 `bands` 然后 `eigen`；都没有时报 `ArtifactError`（4）。
- `dos plot` 按 `--kind` 精确选择 `dos` 或 `pdos`；目标 kind 缺失时报 `ArtifactError`（4）。
- 两个命令都允许 `--outdir` 和公共运行选项；输出默认名、格式后缀、覆盖和源文件保护见第 2 节。
- 本轮不注册 `optics plot`；这是按用户要求跳过光学的明确范围。

## 6. 模块接口

`plotting._common`：

- `HARTREE_TO_EV = 27.211386245988`；
- 图片路径解析/格式选择、惰性 matplotlib 导入、后端选择、保存、显示和关闭。
- `apply_scientific_style(figure)`：统一科研风格；`finalize_figure` 保存前调用，使用
  300 dpi 和 `bbox_inches="tight"`。

`plotting.bands`：

- `plot_bands(data: BandData | EigenData, output=None, *, show=False, force=False) -> Path`
- 只消费数据模型；不读文件。

`plotting.dos`：

- `plot_dos(data: DosData | PdosData, output=None, *, show=False, force=False,
  energy_min=None, energy_max=None, energy_unit=None) -> Path`
- 只消费数据模型；不读文件。

`plotting/__init__.py` 只导出已实现的 `plot_bands`、`plot_dos`；`plotting/optics.py` 保持
非本轮范围。

## 7. 错误与退出码

| 情况 | 异常 | 退出码 |
| --- | --- | --- |
| `-o -`、能量窗/单位组合错误等 CLI 用法 | `UsageError`/argparse | 2 |
| 不支持的图片后缀、能量窗内无数据、无效单位 | `InputError` | 3 |
| 报告/产物缺失、无可用 bands/eigen 或 dos/pdos 产物 | `ArtifactError` | 4 |
| 输出已存在且无 `--force`、写文件失败、输出覆盖源输入产物 | `FileIOError` | 5 |

## 8. 测试

- 使用真实 T05/T06 夹具，不新增二进制夹具；测试图片保存到临时目录。
- 直接运行 Agg smoke tests：能带（标量、自旋、EigenData、节点/Fermi）、
  DOS（标量、自旋）、PDOS（标量、自旋、通道标签）、能量窗、PNG/PDF/SVG。
- 验证输出文件是预期图片格式、默认不显示、数据模型未被修改、单位轴标签正确、已有的
  输出在无 `--force` 时不覆盖。
- 验证公共科研风格：向内刻度、四边刻度、主/次刻度、字体和字号、无图例边框、无网格。
- CLI 验证默认输出名、`-o`、`--force`、源文件保护、`--outdir`、`--kind`、自旋图、
  非 TTY 不等待和退出码。

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T08 三件套、范围/CLI 契约和 entry 文档 | 已完成 |
| R1 | 公共绘图、能带图、DOS/PDOS 图、CLI 和测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约/文档/测试证据复核 | 全部验收行有证据，工作树干净（已完成） |

## 10. 已决定事项

- 按用户要求跳过 T07 光学；T08 本轮只实现能带和 DOS/PDOS 绘图。
- 默认输出名为当前目录的 `bands.png`/`dos.png`；支持 PNG/PDF/SVG，无后缀补 `.png`；
  覆盖需 `--force`。
- 默认只保存；`--show` 显式显示，无显示环境用 Agg 且不弹窗。
- `bands plot` 优先 `.bands.dat`，否则 `.eigen.dat`；不使用 `--file`。
- `dos plot` 用 `--kind` 精确选择总 DOS 或 PDOS；命令行不直接解析 ARES 文件。
- 能带和 DOS 横纵轴使用文件中的 eV/状态密度列；只有 Ha 的 Fermi 头按标准常量换算为
  eV 参考线，不回写数据。
- PDOS 只画通道，不画 total PDOS；自旋通道按 `s_z` 分到 0 上下的正负侧，无 `s_z` 时
  单轴显示。
- 绘图函数只消费数据模型，matplotlib 按需导入；ASE 和 matplotlib 都是基础依赖，缺失按基础
  安装损坏处理。
- 统一科研风格由公共层在保存前应用，不改写 matplotlib 全局 rcParams；所有图使用 300 dpi。
