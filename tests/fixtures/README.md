# 测试夹具

- `ares_runs/`：小型真实 ARES 输出（`<prefix>.json`、`.eigen.dat`、`.bands.dat`、
  `.dos.dat`、`.pdos.dat`）；`T07-EXTRACT_OPTICS` 已按用户要求跳过，当前没有
  `.optics.dat` 夹具或 optics 解析器。
- `ares_runs/scf_si_gamma/`：T04 的真实 ARES SCF 报告、本征值和步骤轨迹；来源和校验和见
  该目录 README。
- `ares_runs/bands_si_gamma/`：T05 的真实 Si line-path bands schema 1 和对应 eigen；
  来源和校验和见该目录 README。
- `ares_runs/bands_o2_spin/`：T05 的真实 O2 共线自旋 line-path bands schema 2 和对应 eigen；
  来源和校验和见该目录 README。
- `ares_runs/pdos_si_gamma/`：T06 的真实 Si 标量 PDOS 运行，含总 DOS 和 32 个 PDOS
  通道；来源和校验和见该目录 README。
- `ares_runs/pdos_o2_spin/`：T06 的真实 O2 共线自旋 PDOS 运行，含总 DOS、16 个自旋
  PDOS 通道和自旋总 DOS 列；来源和校验和见该目录 README。
- `structures/`：ares.cell 结构格式夹具。

每个夹具在任务测试记录中登记夹具来源、输入、单位、提取命令和校验和；不提交受限
VASP 数据、WFC、PAO 或超大二进制文件。

T16 复核了上述报告、能带/eigen 和 DOS/PDOS 夹具的来源记录与正负例覆盖；没有合成
`optics` 数据。
