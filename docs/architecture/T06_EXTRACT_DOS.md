# T06-EXTRACT_DOS 设计

- 状态：已完成（R2）
- 任务：`T06-EXTRACT_DOS`
- 后续宽表：`T35-WIDE_EXPORT` 增加 `--wide` Origin 友好的宽表输出。
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 7.4、7.6 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 8 节、[源码架构](SOURCE_ARCHITECTURE.md)、
  [任务拆分](TASKS.md)
- 后续定位：总体设计 7.1.1 / OQ-08 定义了数据后处理的输入 outdir/prefix 优先、手动
  outdir 搜索多 prefix 报错和 `--file` 最后兜底；本节其余描述是报告存在时的选择顺序。
- 范围：`src/ares_tools/results/dos.py`、`core/schemas.py`、`dos extract` 子命令、测试和
  `tests/fixtures/ares_runs/` 的 DOS/PDOS 夹具；复用 T05 的 `Dataset`/export/fs 基础设施
- 非目标：重新生成或重算 DOS/PDOS、读取投影能带 `.bands.proj.dat`、读取 WFC/PAO/波函数、
  绘图（T08）、能带/光学提取、配置生成

## 1. 目标

实现 `dos extract`：

- 读取 ARES `.dos.dat`（DOS schema 1）和 `.pdos.dat`（PDOS schema 1）。
- 保留 ARES 的能量网格、总 DOS/积分态、自旋上/下列、PDOS 通道标签和费米元数据。
- 通过 `--kind total|pdos` 选择总 DOS 或 PDOS；通过 `--spin all|up|down` 选择自旋。
- 转换成中立的 `Dataset`，复用 T05 的长表 CSV/TSV/JSON 导出和原子写；T35 另加宽表和
  带注释的 `.dat`。
- 通过 T04 的报告/产物发现选择默认输入，并支持 `--file` 显式覆盖。

不自行生成或重算 DOS；只读取 ARES 输出。

## 2. 数据模型

所有数据模型使用冻结 dataclass，科学量字段带单位后缀。

### 2.1 行与通道

| 类型 | 字段 |
| --- | --- |
| `DosRow` | `energy_ha`、`energy_ev`、`dos_states_per_ev`、`integrated_states`、`dos_up_states_per_ev`、`dos_down_states_per_ev` |
| `PdosRow` | `energy_ha`、`energy_ev`、`total_states_per_ev`、`channel_values`、`dos_up_states_per_ev`、`dos_down_states_per_ev` |
| `PdosChannel` | `channel`、`atom`、`species`、`orbital`、`angular_momentum`、`m`、`j`、`m_j`、`s_z`、`label` |

- 标量 DOS/PDOS 的 `dos_up_states_per_ev`/`dos_down_states_per_ev` 为 `None`；自旋文件保留
  两个数值。
- `channel`、`atom`、`species`、`orbital` 保持 ARES 的 1-based 语义；`channel_values` 按
  通道在文件中的顺序排列。
- `PdosChannel` 的 `m`、`j`、`m_j`、`s_z` 和 `label` 可为空；`label` 保存去掉外层引号后的
  字面文本，空标签保存为 `None`。
- `s_z` 用于共线自旋通道选择；存在无 `s_z` 的通道（例如自旋轨道 `j/m_j` 通道）时，只允许
  `--spin all`。

### 2.2 聚合模型

`DosData`：

- `schema`（DOS schema 1）
- `target_fermi_energy_ha`、`target_fermi_energy_ev`
- `source_fermi_energy_ha`、`source_fermi_energy_ev`
- `target_fermi_up_ev`、`target_fermi_down_ev`（自旋文件；可为空）
- `nspin`（1 或 2）
- `rows: tuple[DosRow, ...]`

`PdosData`：

- `schema`（PDOS schema 1）
- 与 DOS 相同的费米字段
- `spilling`（可为空）、`channel_angles`（可为空）
- `nspin`（1 或 2）
- `channels: tuple[PdosChannel, ...]`
- `rows: tuple[PdosRow, ...]`

公开函数：

- `read_total(path) -> DosData`
- `read_projected(path) -> PdosData`
- `to_dataset(data, *, spin="all") -> Dataset`

## 3. 文件解析

### 3.1 通用规则

- 首行必须为：
  - `# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV`；
  - `# ARES PDOS schema=1 energy_units=Ha,eV dos_unit=states/eV`。
- 检查 schema、`energy_units=Ha,eV`、`dos_unit=states/eV` 和精确列名/顺序；不支持 schema、
  未知格式或未知列名列头明确失败。
- 文件按 UTF-8 逐行读取；缺文件/权限错误分别映射为 `ArtifactError`/`FileIOError`。
- 逐行校验字段数、必需数值的有限性；坏行立即失败，不跳过坏行继续输出。
- 至少需要一行数据；列头之后允许空行和其他注释行，但非空数据行必须符合列数。
- 只接受上述格式；不解析 `.bands.proj.dat`、日志或二进制状态。

### 3.2 DOS

首行后、列头前解析可选的费米注释：

- `target_fermi_energy_ha`、`target_fermi_energy_ev`；
- `source_fermi_energy_ha`、`source_fermi_energy_ev`；
- 自旋文件的 `target_fermi_up_ev`、`target_fermi_down_ev`。

列顺序固定为以下两种：

```text
energy_ha energy_ev dos_states_per_ev integrated_states
energy_ha energy_ev dos_states_per_ev integrated_states dos_up_states_per_ev dos_down_states_per_ev
```

标量文件得到 `nspin=1`；含上/下 DOS 列的文件得到 `nspin=2`。费米头缺失时对应字段为
`None`。

### 3.3 PDOS

首行后、列头前解析：

- 与 DOS 相同的可选费米注释；
- 可选 `# spilling=<finite float>`；
- 可选 `# channel_angles=<text>`（原样保留文本）；
- 每个通道一行：

```text
# channel=<1-based> atom=<1-based> species=<1-based> orbital=<1-based> l=<int>
  m=<int> [s_z=<float>] label="<text>"
  # 或 j=<float> m_j=<float> label="<text>"
```

通道行必须按从 1 开始的顺序出现；通道元数据解析失败、缺字段或字段类型错误明确失败。
列头必须是：

```text
energy_ha energy_ev total_states_per_ev channel_1 ... channel_N
energy_ha energy_ev total_states_per_ev channel_1 ... channel_N dos_up_states_per_ev dos_down_states_per_ev
```

`N` 必须等于通道行数；`channel_N` 必须与通道顺序一致。标量 PDOS 得到 `nspin=1`；
含上/下列的文件得到 `nspin=2`。每行数值按列解析为有限浮点，通道值数量必须等于通道数。

## 4. 自旋选择

`to_dataset(data, *, spin="all")` 负责 DOS/PDOS 的自旋选择，`spin` 取
`"all"`、`"up"`、`"down"`：

- `all`：保留文件中的全部列。
- 标量 DOS/PDOS（`nspin=1`）只允许 `all`；`up`/`down` 使用 `InputError`（退出码 3）。
- 自旋 DOS（`nspin=2`）：
  - `up` 输出 `energy_ha`、`energy_ev`、`dos_up_states_per_ev`；
  - `down` 输出 `energy_ha`、`energy_ev`、`dos_down_states_per_ev`。
- 自旋 PDOS（`nspin=2`）：
  - `up` 只选择 `s_z > 0` 的通道，输出 `energy_ha`、`energy_ev`、所选
    `channel_N`（保持源通道编号）、`dos_up_states_per_ev`；
  - `down` 只选择 `s_z < 0` 的通道，输出 `energy_ha`、`energy_ev`、所选
    `channel_N`（保持源通道编号）、`dos_down_states_per_ev`；
  - 若存在无 `s_z` 的通道，或没有匹配通道，使用 `InputError`；不静默丢弃通道。
- 自旋选择不保留全自旋的 `total_states_per_ev` 或 `integrated_states`；需要全自旋列时
  使用 `all`。
- 选择不改变能量值、通道数值、顺序、单位和费米元数据；导出 metadata 中的
  `spin_channels` 和 `channels` 反映实际输出。

## 5. 输入选择与 CLI

```text
arestools dos extract --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                       [--file FILE] [--kind total|pdos]
                       [--spin all|up|down]
                       [--format csv|tsv|dat|json] [-o|--output FILE] [--force]
                       [--wide] [--relative-to-fermi]
```

- `--kind total|pdos`，默认 `total`。
  - `total` 选择 `dos` 产物；
  - `pdos` 选择 `pdos` 产物。
- 按 T36 的 `resolve_data_source` 定位：输入配置的 outdir/prefix 优先；报告存在时优先
  使用其声明；报告缺失或未声明时按规范文件名查找。只给 outdir 且配置/命令行都没有
  prefix、并匹配到多个不同 prefix 时，报错并要求用 `--prefix` 指定。
- 未找到目标 kind 的可用产物时使用 `ArtifactError`（退出码 4），并提示可用 `--file`。
- `--file FILE` 为显式产物路径，相对当前工作目录解析；仍按 `--kind` 对应的首行校验。
  文件种类与 `--kind` 不一致时报 `ArtifactError`，并提示切换 `--kind`。
- `--spin all|up|down`，默认 `all`；`up`/`down` 对应 ARES 数字自旋 1/2。
- 默认 `--format csv`、默认输出到 stdout（`-o -`）；`-o FILE`/`--output FILE` 写文件。
  `--format dat` 省略 `-o` 时按 `<prefix>.arestools.dos.dat` 或
  `<prefix>.arestools.pdos.dat` 写文件；双自旋源拆成 `.up.dat`/`.down.dat`。
- 输出文件默认拒绝覆盖；只有显式 `--force` 才允许覆盖已有普通输出文件。
- 即使 `--force`，也不允许把输出解析为当前选中的输入产物本身；源数据保持只读。
- 文件输出先写同目录临时文件，再原子替换；不自动创建父目录。

## 6. Dataset 与导出

### 6.1 通用 Dataset

复用 `core.schemas` 的 `ColumnSpec`、`Dataset`、`DATASET_SCHEMA`；增加
`ARES_DOS_SCHEMA = 1`、`ARES_PDOS_SCHEMA = 1`。`Dataset.schema` 是导出 schema 1；
源 schema 放在 `metadata["source_schema"]`。

### 6.2 T06 列

DOS（标量）：

```text
energy_ha energy_ev dos_states_per_ev integrated_states
```

DOS（自旋，`--spin all`）：

```text
energy_ha energy_ev dos_states_per_ev integrated_states dos_up_states_per_ev dos_down_states_per_ev
```

DOS（`--spin up|down`）：

```text
energy_ha energy_ev dos_up_states_per_ev
energy_ha energy_ev dos_down_states_per_ev
```

PDOS（标量）：

```text
energy_ha energy_ev total_states_per_ev channel_1 ... channel_N
```

PDOS（自旋，`--spin all`）：

```text
energy_ha energy_ev total_states_per_ev channel_1 ... channel_N dos_up_states_per_ev dos_down_states_per_ev
```

PDOS（`--spin up|down`）：

```text
energy_ha energy_ev <selected channel_N...> dos_<selected>_states_per_ev
```

列单位：

- `energy_ha`：`Ha`；
- `energy_ev`：`eV`；
- `dos_states_per_ev`、`total_states_per_ev`、`channel_N`、`dos_up_states_per_ev`、
  `dos_down_states_per_ev`：`states/eV`；
- `integrated_states`：`states`。

### 6.3 Metadata

公共键：

- `source_format`：`dos` 或 `pdos`；
- `source_schema`：1；
- `energy_units`：`["Ha","eV"]`；
- `dos_unit`：`"states/eV"`；
- `spin_channels`：实际输出中的自旋编号升序列表；标量为 `[1]`，自旋全部为 `[1,2]`，
  选择为 `[1]` 或 `[2]`；
- `nspin`：源文件 1 或 2；
- `spin_polarized`：源文件是否为自旋极化；
- `target_fermi_energy_ha`、`target_fermi_energy_ev`、
  `source_fermi_energy_ha`、`source_fermi_energy_ev`、
  `target_fermi_up_ev`、`target_fermi_down_ev`；源文件缺失时为 `null`。

PDOS 额外键：

- `spilling`、`channel_angles`；
- `channels`：实际输出通道的数组，每项为
  `{"channel": ..., "atom": ..., "species": ..., "orbital": ..., "l": ..., "m": ...,
  "j": ..., "m_j": ..., "s_z": ..., "label": ...}`。

### 6.4 JSON / CSV / TSV

沿用 T05 的 `Dataset` 导出契约：

- JSON 顶层 `schema`、`kind`、`metadata`、`columns`、`rows`；
- CSV/TSV 注释头 `# schema=1`、`# kind=...`、`# columns=<JSON>`、
  `# metadata=<JSON>`；
- `kind` 为 `dos` 或 `pdos`；空值为 `null`/空字段；浮点使用最短 roundtrip 表示；
- `dos`/`pdos` 的 `kind` 与 T05 的 `eigen`/`bands` 区分。

## 7. 错误与退出码

| 情况 | 异常 | 退出码 |
| --- | --- | --- |
| argparse 选择值错误等用法问题 | `UsageError`/argparse | 2 |
| 标量数据请求 `--spin up/down`、自旋选择无匹配通道、通道缺少 `s_z` | `InputError` | 3 |
| 报告/产物缺失、kind 或文件种类不一致、数据文件格式/schema/坏行、显式文件不存在 | `ArtifactError` | 4 |
| 数据读取权限/IO、输出覆盖冲突、写文件 I/O | `FileIOError` | 5 |

输入数据文件按只读解析；只写显式输出文件；所选输入产物不可被输出覆盖（即使使用
`--force`）。

## 8. 测试与夹具

- 真实夹具：
  - `tests/fixtures/ares_runs/pdos_si_gamma/`：基于真实 Si SCF 态的标量 PDOS 运行，包含
    `.dos.dat`（4 列）和 `.pdos.dat`（32 个投影通道）；
  - `tests/fixtures/ares_runs/pdos_o2_spin/`：基于真实 O₂ 自旋 SCF 态的自旋 PDOS 运行，
    包含 `.dos.dat`（6 列）和 `.pdos.dat`（16 个自旋通道及自旋总 DOS 列）。
- 夹具包含输入、报告、`.dos.dat`、`.pdos.dat`；不提交日志、`.eigen.dat`、密度/波函数/WFC、
  结构或赝势输入。报告中的机器相关路径改为相对路径。
- 测试覆盖：真实 DOS/PDOS、标量/自旋、Fermi/spilling/channel_angles、通道标签、自旋选择、
  标量拒绝自旋选择、坏头/错列/坏行/非有限值、通道数不一致、Dataset/CSV/TSV/JSON、
  `--kind`/`--file`/`--spin`、输出覆盖/强制/源文件保护、stdout 纯净、非 TTY 和退出码。

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T06 三件套、CLI/导出契约和 entry 文档 | 已完成 |
| R1 | 读取、Dataset 转换、CLI、真实夹具和测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约/文档/测试证据复核 | 全部验收行有证据，工作树干净（已完成） |

## 10. 已决定事项

- `--kind` 默认 `total`；`--file` 必须与 `--kind` 对应，`kind` 不一致报错。
- 默认按 T36 的定位规则选择 `dos` 或 `pdos` 产物；不使用能带/投影能带产物替代。
- `--spin up/down` 仅用于自旋极化数据；标量数据只允许 `all`。
- 自旋 DOS 选择输出能量列和所选上/下 DOS 列；自旋 PDOS 选择输出能量列、所选通道和所选
  自旋总 DOS 列；不保留全自旋 total/integrated 列。
- PDOS 自旋选择要求通道带 `s_z`；存在无 `s_z` 通道或没有匹配通道时报错，不静默丢弃。
- 默认 CSV 输出到 stdout；`--format dat` 省略 `-o` 时按 prefix 写默认文件并在双自旋时
  拆分；覆盖需 `--force`；源输入产物不可覆盖。
- 复用 T05 的 Dataset/export/fs 契约；不新增依赖，不重算 DOS。
