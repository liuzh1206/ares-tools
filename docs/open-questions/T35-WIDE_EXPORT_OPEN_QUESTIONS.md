# T35-WIDE_EXPORT 开放问题

## T35-OQ-01：默认能量参考

- 决定：宽表默认保持数据中的原始 eV 值；`--relative-to-fermi` 显式减去标量 Fermi。
- 理由：与现有 extract 的绝对 eV 语义一致；需要画能带/ DOS 相对 Fermi 时显式选择。

## T35-OQ-02：自旋列命名

- 决定：只保留一个自旋时用 `bandN`；保留两个自旋时用 `bandN_up`、`bandN_down`。
- 理由：既保留简洁列名，也避免同一 k 点的两个自旋列重名；按带号为主序方便比较。

## T35-OQ-03：PDOS 通道聚合

- 决定：PDOS 宽表只输出通道列 `channel_1`...，不自动按原子/轨道汇总。
- 理由：自动汇总需要新的物理规则；当前数据模型提供的是逐通道数值。通道元数据仍在
  JSON/Dataset metadata 中。

## T35-OQ-04：宽表注释头

- 决定：宽表 CSV/TSV 不写 `#` 注释头；`.dat` 保留 `#` 元数据注释；JSON 仍包含
  metadata。
- 理由：用户明确要求可直接进 Origin 的数据表；注释描述可自行处理。

## T35-OQ-05：是否直接输出 `.dat`

- 决定：增加 `--format dat`，用空格分隔，并在数据表前保留 `#` 元数据注释。
- 理由：用户需要直接生成带注释的 `.dat` 数据文件。

## T35-OQ-06：`.dat` 默认命名和自旋文件

- 决定：省略 `-o` 且 `--format dat` 时写 `<prefix>.arestools.<kind>.dat`；双自旋数据
  写 `<prefix>.arestools.<kind>.up.dat` 和 `.down.dat`，不生成合并的 `.dat`。
- 理由：用户要求以 prefix 命名作为默认，并按自旋拆成两个文件，便于直接导入 Origin/gnuplot。
