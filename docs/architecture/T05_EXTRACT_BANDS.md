# T05-EXTRACT_BANDS 设计

- 状态：已完成（R2）
- 任务：`T05-EXTRACT_BANDS`
- 后续宽表：`T35-WIDE_EXPORT` 增加 `--wide` Origin 友好的宽表输出。
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 7.3、7.6 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 8 节、[源码架构](SOURCE_ARCHITECTURE.md)、
  [任务拆分](TASKS.md)
- 后续定位：总体设计 7.1.1 / OQ-08 定义了数据后处理的输入 outdir/prefix 优先、手动
  outdir 搜索多 prefix 报错和 `--file` 最后兜底；本节其余描述是报告存在时的选择顺序。
- 范围：`src/ares_tools/results/bands.py`、`results/_common.py`、`core/schemas.py`、
  `core/export.py`、`core/fs.py`、`ares/config.py` 的 line path TOML 读取兼容、`bands extract`
  子命令、测试和 `tests/fixtures/ares_runs/` 的能带夹具
- 非目标：重新计算本征值/能带、读取 WFC/PAO/波函数、绘图（T08）、DOS/光学、配置生成

## 1. 目标

实现 `bands extract`：

- 读取 ARES `.eigen.dat`（eigen schema 1）和 `.bands.dat`（bands schema 1/2）。
- 保留 ARES 的数字自旋、1-based k/band 索引、分数 k 坐标、k 权重/占据、路径坐标和高对称节点。
- 按自旋、能带范围、能量窗口筛选，保持其余数值和元数据不变。
- 转换成中立的 `Dataset`，导出长表 CSV/TSV/JSON；T35 另加宽表和带注释的 `.dat`，
  保持原始浮点精度。
- 通过 T04 的报告/产物发现选择默认输入，并支持 `--file` 显式覆盖。
- 让读取层接受 ARES line k 路径中标签字符串与坐标数值混合的数组写法。

## 2. 数据模型

所有数据模型使用冻结 dataclass，科学量字段带单位后缀。

### 2.1 行与节点

| 类型 | 字段 |
| --- | --- |
| `EigenRow` | `spin`、`k_index`、`kx`、`ky`、`kz`、`k_weight`、`band_index`、`eigenvalue_ha`、`eigenvalue_ev`、`weighted_occupation` |
| `BandRow` | `k_index`、`path_coordinate`、`kx`、`ky`、`kz`、`band_index`、`eigenvalue_ha`、`eigenvalue_ev`、`spin` |
| `BandNode` | `k_index`、`label`（可空） |

- `k_index`、`band_index` 和节点索引保持 ARES 的 1-based 语义；不自作主张改成 0-based。
- `spin` 保持 ARES 数字编号；bands schema 1 是标量文件，隐式使用 spin 1 写入模型和导出列。
- `k_weight` 与 `weighted_occupation` 在 eigen 文件中允许 `unavailable`，模型保存为 `None`。
- `path_coordinate` 保持 ARES 的累计分数晶格路径长度，不做单位换算或重算。

### 2.2 聚合模型

`EigenData`：

- `schema`（eigen schema 1）
- `calculation`、`scf_iteration`、`ionic_evaluation`、`scf_converged`
- `fermi_energy_ha`、`fermi_energy_ev`、`fermi_up_ha`、`fermi_down_ha`
- `nspin`、`noncolin`、`npol`、`lspinorb`、`occupation_convention`
- `rows: tuple[EigenRow, ...]`

`BandData`：

- `schema`（bands schema 1 或 2）
- `fermi_energy_ha`（schema 1；可为空）
- `fermi_up_ha`、`fermi_down_ha`（schema 2；可为空）
- `nodes: tuple[BandNode, ...]`
- `rows: tuple[BandRow, ...]`

`read(path)` 根据首行格式标识自动分派；`filter(data, ...)` 返回同类型的新对象；
`to_dataset(data)` 生成 Dataset。

## 3. 文件解析

### 3.1 通用规则

- 只接受文件头明确为 `# ARES eigen schema=1 ...` 或 `# ARES bands schema=1/2 ...` 的文件。
- 检查 schema、`energy_units=Ha,eV`、`k_coordinate=crystal` 和精确列名/顺序；不支持 schema、
  未知格式或未知列名明确失败。
- 文件按 UTF-8 逐行读取；缺文件/权限错误分别映射为 `ArtifactError`/`FileIOError`。
- 逐行校验字段数、必需数值的有限性；坏行立即失败，不跳过坏行继续输出。
- 元数据中的 `unavailable` 对可选字段映射为 `None`；必需数值字段出现 `unavailable` 或
  非有限值则报错。
- bands schema 2 的 spin 块之间允许空行；其他空行/注释行允许忽略，但列头之后的非空数据行
  必须符合列数。
- 首次出现列头之后不再接受另一个列头；至少需要一行数据。

### 3.2 Eigen

首行后、列头前解析：

- `calculation`、`scf_iteration`、`ionic_evaluation`、`scf_converged`；
- `fermi_energy_ha`/`fermi_energy_ev`；
- 可选 `fermi_up_ha`/`fermi_down_ha`；
- 可选 `nspin`/`noncolin`/`npol`、`lspinorb`；
- `occupation_convention`。

列顺序固定为：

```text
spin k_index kx ky kz k_weight band_index eigenvalue_ha eigenvalue_ev weighted_occupation
```

`k_weight`、`weighted_occupation` 接受有限数值或 `unavailable`；其他数值列必须是有限数。

### 3.3 Bands

首行后、列头前解析可选的费米行、`# node` 行和其他元数据注释：

- `fermi_energy_ha`（schema 1）；
- `fermi_up_ha`/`fermi_down_ha`（schema 2）；
- `# node <k_index> <label>`（ARES2026 当前写法，空标签省略为 `# node <k_index>`）；
  兼容旧 `# node\t<k_index>\t<label>`；空标签保存为 `None`；
- 其他未知注释行忽略，不参与状态判断。

列顺序固定为：

```text
k_index path_coordinate kx ky kz band_index eigenvalue_ha eigenvalue_ev [spin]
```

schema 1 没有 spin 列，隐式 spin 1；schema 2 的 spin 只能是 1 或 2。节点索引必须落在
1-based k 点范围内。

## 4. 筛选

`filter(data, *, spin=None, band_min=None, band_max=None, energy_min=None, energy_max=None,
energy_unit=None)`：

- `spin` 为 ARES 数字自旋编号；`None` 表示不过滤。
- `band_min`/`band_max` 为 1-based 闭区间带范围；只给一侧时按单侧限制。
- `energy_min`/`energy_max` 为闭区间；给出任一端时必须给出 `energy_unit` 且为 `ha` 或 `ev`，
  使用对应的 `eigenvalue_ha`/`eigenvalue_ev` 列比较。
- 一侧能量边界不能单独取消单位；非法数值、非法范围、未知单位使用 `InputError`（退出码 3）。
- 筛选保持行原始精度、顺序、节点和其他元数据；`spin_channels` 等导出派生信息按筛选后
  数据集生成。
- 筛选后没有行时抛出 `InputError`，不输出空数据集。

CLI 映射：

- `--spin all|up|down`：`all` → `None`，`up` → 1，`down` → 2；
- `--band-range MIN MAX`：闭区间；
- `--energy-window MIN MAX --energy-unit ha|ev`：闭区间；缺少单位或只写单位不写窗口为
  `UsageError`（退出码 2）；
- 默认不筛选。

## 5. 输入选择与 CLI

```text
arestools bands extract --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                        [--file FILE]
                        [--spin all|up|down]
                        [--band-range MIN MAX]
                        [--energy-window MIN MAX --energy-unit ha|ev]
                        [--format csv|tsv|dat|json] [-o|--output FILE] [--force]
                        [--wide] [--relative-to-fermi]
```

- 按 T36 的 `resolve_data_source` 定位：输入配置的 outdir/prefix 优先；报告存在时优先使用
  其声明且实际存在的 `bands` 产物，其次 `eigen`；报告缺失或未声明时按规范文件名查找。
  只给 outdir 且配置/命令行都没有 prefix、并匹配到多个不同 prefix 时，报错并要求用
  `--prefix` 指定。
- `--file FILE` 为显式产物路径，相对当前工作目录解析；仍按首行格式校验 schema。
- 默认 `--format csv`、默认输出到 stdout（`-o -`）；`-o FILE`/`--output FILE` 写文件。
  `--format dat` 省略 `-o` 时按 `<prefix>.arestools.band.dat` 写文件；双自旋源拆成
  `.up.dat`/`.down.dat`。
- 不使用 projection 产物替代 bands/eigen；`--wide` 和 `--relative-to-fermi` 的布局由
  T35 定义。
- 输出文件默认拒绝覆盖；只有显式 `--force` 才允许覆盖已有普通输出文件。
- 即使 `--force`，也不允许把输出解析为当前选中的输入产物本身；源数据保持只读。
- 文件输出先写同目录临时文件，再原子替换；不自动创建父目录。

## 6. Dataset 与导出

### 6.1 通用 Dataset

`core.schemas`：

- `ColumnSpec(name, unit)`；
- `Dataset(schema, kind, metadata, columns, rows)`；
- `DATASET_SCHEMA = 1`、`ARES_EIGEN_SCHEMA = 1`、`ARES_BANDS_SCHEMAS = (1, 2)`。

`Dataset.schema` 是导出 schema 1，不是 ARES 输入/文件 schema；源 schema 放在
`metadata["source_schema"]`。

### 6.2 T05 列

Eigen（保持 ARES 列顺序）：

```text
spin k_index kx ky kz k_weight band_index eigenvalue_ha eigenvalue_ev weighted_occupation
```

Bands（schema 1/2 都使用该顺序；schema 1 增加隐式 spin=1）：

```text
k_index path_coordinate kx ky kz band_index eigenvalue_ha eigenvalue_ev spin
```

列单位：`kx`/`ky`/`kz`/`path_coordinate` 为 `crystal`，`eigenvalue_ha` 为 `Ha`，
`eigenvalue_ev` 为 `eV`，自旋、索引、k 权重和占据列为空单位。

### 6.3 Metadata

公共键：

- `source_format`：`eigen` 或 `bands`；
- `source_schema`：1 或 2；
- `energy_units`：`["Ha","eV"]`；
- `k_coordinate`：`"crystal"`；
- `spin_channels`：筛选后数据集中自旋编号的升序列表；
- `nspin`：eigen 头中声明值（没有则 `null`）；bands schema 1/2 分别为 1/2。

Eigen 额外键：`calculation`、`scf_iteration`、`ionic_evaluation`、`scf_converged`、
`fermi_energy_ha`、`fermi_energy_ev`、`fermi_up_ha`、`fermi_down_ha`、`noncolin`、`npol`、
`lspinorb`、`occupation_convention`。

Bands 额外键：`fermi_energy_ha`、`fermi_up_ha`、`fermi_down_ha`、`nodes`；`nodes` 为
`{"k_index": ..., "label": ...}` 数组。

### 6.4 JSON

```json
{
  "schema": 1,
  "kind": "bands",
  "metadata": {"source_format": "bands", "source_schema": 2},
  "columns": [
    {"name": "k_index", "unit": null},
    {"name": "eigenvalue_ha", "unit": "Ha"}
  ],
  "rows": [[1, -0.5]]
}
```

`kind` 为 `eigen` 或 `bands`；`rows` 为按列排列的数组；无值写 `null`。

### 6.5 CSV/TSV

文件开头为注释头：

```text
# schema=1
# kind=bands
# columns=<JSON array of {name, unit}>
# metadata=<JSON object>
```

随后是列名行和数据行。空值写空字段；浮点使用 Python 的最短 roundtrip 表示，不做固定小数
位截断。CSV 使用逗号、TSV 使用制表符；换行为 LF。

## 7. 错误与退出码

| 情况 | 异常 | 退出码 |
| --- | --- | --- |
| 参数选择、缺少 `--energy-unit` 等 CLI 语义 | `UsageError` | 2 |
| 筛选值/范围无效、筛选结果为空 | `InputError` | 3 |
| 报告/产物缺失、数据文件格式/schema/坏行、显式文件不存在 | `ArtifactError` | 4 |
| 数据读取权限/IO、输出覆盖冲突、写文件 I/O | `FileIOError` | 5 |

输入数据文件按只读解析；只写显式输出文件；所选输入产物不可被输出覆盖（即使使用
`--force`）。

## 8. 配置读取兼容

真实 ARES line k 路径的 `path` 节点数组含字符串标签和数值坐标混合类型，标准
`toml` 解析器会以同质数组规则拒绝。`config.load` 先按标准 TOML 解析；遇到同质数组错误时
使用只放宽数组元素类型检查的兼容解码器重新读取，其他名称、枚举、标量和结构规则仍走
`vocabulary/`标准检查。生成仍按 ARES 输入格式输出，不引入新依赖。

## 9. 测试与夹具

- 真实夹具：
  - `tests/fixtures/ares_runs/scf_si_gamma/`：T04 的标量 SCF eigen（权重/占据为数值）；
  - `tests/fixtures/ares_runs/bands_si_gamma/`：真实 Si line-path bands schema 1 及对应 eigen
    （权重/占据为 `unavailable`）；
  - `tests/fixtures/ares_runs/bands_o2_spin/`：真实共线自旋 O₂ line-path bands schema 2
    及对应 eigen。
- 夹具包含 `ares.toml`、`ares.json`、`ares.bands.dat`/`ares.eigen.dat`；不提交日志、投影、
  WFC、二进制状态、结构和赝势输入。夹具报告中的机器相关路径已改为相对路径。
- 测试覆盖：真实 eigen/bands、schema 1/2、标量/共线自旋、节点、费米元数据、`unavailable`、
  筛选、坏行/错列/不支持 schema、空结果、CSV/TSV/JSON、stdout 纯净、输出文件覆盖/强制/
  原子写、非 TTY 和退出码。

## 10. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T05 三件套、CLI/导出契约和 entry 文档 | 已完成 |
| R1 | 读取、筛选、Dataset/export、CLI、真实夹具和测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约/文档/测试证据复核 | 全部验收行有证据，工作树干净（已完成） |

## 11. 已决定事项

- 默认优先 bands，其次 eigen；报告仍是输入上下文的一部分；`--file` 覆盖默认选择。
- 筛选参数为自旋、带范围、能量窗口；能量窗口单位必须显式；空结果报错。
- 默认 CSV 输出到 stdout；`--format dat` 省略 `-o` 时按 prefix 写默认文件并在双自旋时
  拆分；覆盖需 `--force`；源输入产物不可覆盖。
- Eigen 的 `unavailable` 可选字段映射为缺失值，CSV 空字段、JSON `null`；必需数值不宽容。
- Bands schema 1 隐式 spin 1；schema 2 使用文件中 1/2。
- Dataset schema 1、columns 对象、CSV/TSV 注释头和 JSON 字段按第 6 节固定。
- ARES line k 路径混合数组在配置读取层兼容，不改变其他 TOML 规则。
