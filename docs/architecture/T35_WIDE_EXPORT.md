# T35-WIDE_EXPORT 设计

- 状态：已完成（R4）
- 任务：`T35-WIDE_EXPORT`
- 依据：[T05-EXTRACT_BANDS](T05_EXTRACT_BANDS.md)、[T06-EXTRACT_DOS](T06_EXTRACT_DOS.md)、
  [T34-SCALAR_FERMI](T34_SCALAR_FERMI.md)
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T34-SCALAR_FERMI`

## 1. 目标

给 `bands extract` 和 `dos extract` 增加可直接导入 Origin 的宽表输出：

```text
bands: kline,band1,band2,...
dos total: energy_ev,dos
dos spin: energy_ev,dos_up,dos_down
dos pdos: energy_ev,channel_1,channel_2,...
```

宽表层支持 plain CSV/TSV 和带 `#` 元数据注释、空格分隔的 `.dat`，每行一个 k 点或
能量点。用户明确要求 `.dat` 带注释；数值单位分别为 eV 和 states/eV。

## 2. CLI 与布局

- `bands extract` 和 `dos extract` 增加 `--wide`。
- 增加 `--relative-to-fermi`；只能与 `--wide` 一起使用。能带值或 DOS 能量减去标量 Fermi。
- 宽表命令保留 `--format csv|tsv|dat|json`、`--output`、`--force` 和筛选选项：
  - 能带：`--spin`、`--band-range`、`--energy-window` 在转置前生效；
  - DOS/PDOS：`--kind`、`--spin` 在转置前生效。
- 宽表 CSV/TSV 不输出 `#` 元数据行；`dat` 使用空格分隔并保留 `#` 元数据头；JSON 宽表
  仍使用 Dataset JSON 结构并包含宽列元数据。
- `.dat` 的默认命名：省略 `-o` 时写 `<prefix>.arestools.band.dat`、
  `<prefix>.arestools.dos.dat`、`<prefix>.arestools.pdos.dat`；CSV/TSV/JSON 默认仍写
  stdout。显式 `-o` 时按给定路径写，自旋拆分时在扩展名前插入 `.up`/`.down`。
- 自旋极化数据的 `.dat` 拆成 `<prefix>.arestools.<kind>.up.dat` 和 `.down.dat`，
  拆分后的文件不再带 `_up`/`_down` 列后缀；CSV/TSV/JSON 保留合并的自旋视图。
- 长表 CSV/TSV/JSON 输出保持不变；`.dat` 长表同样保留注释并按自旋拆分规则处理。
- Bands/DOS 提取菜单提供 `dat` 格式、宽表和相对 Fermi 开关；输出留空时使用 `.dat`
  默认命名。

## 3. 能带宽表

- 第一列 `kline`：`BandData` 取 `path_coordinate`（crystal），`EigenData` 取 `k_index`。
- 每个能量点一行，按 `k_index` 升序。
- 能带列按 `band_index` 升序；默认名称 `band1`、`band2`...。
- 如果筛选后还剩多个自旋，列名加后缀：`band1_up`、`band1_down`、`band2_up`...
  （按带号为主序）；只有一个自旋时不加后缀。
- 能带值使用 `eigenvalue_ev`；`--relative-to-fermi` 时减去标量 `E_F`。
- 被 `--energy-window` 去掉的单元写空字段；不删除仍含其他能带的 k 点。
- 标量 Fermi 来源优先 CLI 报告 `summary.fermi_energy_ha`，否则数据标量/平均值。

## 4. DOS/PDOS 宽表

- 第一列 `energy_ev`（eV）；`--relative-to-fermi` 时减去标量 Fermi。
- 总 DOS：
  - 非自旋或 `--spin up|down`：`energy_ev,dos`；
  - `--spin all` 且双自旋：`energy_ev,dos_up,dos_down`。
- PDOS：
  - `energy_ev` 后跟所选通道列 `channel_1`、`channel_2`...；
  - 不汇总到轨道/原子，不添加 total/spin 汇总列；通道选择复用现有 `--spin` 逻辑。
- 能量窗不是 `dos extract` 的新选项；保持现有提取行为。
- 标量 Fermi 优先 CLI 报告，否则数据标量 target/source。

## 5. 非目标

- 不删除或改写现有长表，不改变筛选/单位/通道顺序。
- 不增加新的原子/轨道聚合或新数据种类；重点是可直接导入 Origin 的宽表列数据形态。
- 不新增原子/轨道汇总、展宽、平滑或插值。
- 不改变 `bands plot`/`dos plot` 行为。

## 6. 验收

- 能带非自旋宽表列为 `kline,band1,...`，行数等于 k 点数。
- 自旋能带列带 `_up`/`_down` 且同一 k 点合并在同一行。
- DOS 总宽表、自旋宽表、PDOS 通道宽表列正确。
- `--relative-to-fermi` 使用标量 Fermi；缺少 Fermi 时报错。
- 宽表 CSV/TSV 没有 `#` 注释头，现有长表/JSON/CLI 测试保持。
- 省略 `-o` 且 `--format dat` 时使用 `<prefix>.arestools.<kind>.dat`；双自旋拆成
  `.up.dat`/`.down.dat`，不生成合并文件。
