# 测试夹具

- `ares_runs/`：小型真实 ARES 输出（`<prefix>.json`、`.eigen.dat`、`.bands.dat`、
  `.dos.dat`、`.pdos.dat`、`.optics.dat` 等）。
- `structures/`：POSCAR 和 ARES 结构格式夹具（如 `ares.cell`）。

每个夹具在任务测试记录中登记 ARES 版本/提交、输入、单位、提取命令和校验和；不提交受限
VASP 数据、WFC、PAO 或超大二进制文件。
