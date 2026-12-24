# T06-EXTRACT_DOS 测试矩阵

- 当前阶段：R1
- 设计：[T06-EXTRACT_DOS 设计](../architecture/T06_EXTRACT_DOS.md)
- 状态：[T06-EXTRACT_DOS 状态](../implementation-notes/T06-EXTRACT_DOS_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| DOS-A1 | 总 DOS 读取 | 真实标量 4 列/自旋 6 列、Fermi 头、单位和 nspin 正确 | 待实现 | 待验证 |
| DOS-A2 | PDOS 读取 | 真实标量/自旋 PDOS、`# channel=...`、标签、spilling、自旋附加列正确 | 待实现 | 待验证 |
| DOS-A3 | 自旋选择 | 标量只允许 `all`；自旋 up/down 选择正确列/通道，标量或不匹配报错 | 待实现 | 待验证 |
| DOS-A4 | Dataset/export | 列、单位、metadata、kind、CSV/TSV/JSON 和原始精度正确 | 待实现 | 待验证 |
| DOS-A5 | 输入选择/CLI | `--kind` 优先级、`--file`、`--spin`、`--format`/`-o`/`--force` 正确 | 待实现 | 待验证 |
| DOS-A6 | 验证边界 | 缺失/坏文件、坏头/错列/坏行/非有限值、kind 不一致、stdout 纯净、非 TTY 和退出码正确 | 待实现 | 待验证 |
| DOS-A7 | 输出安全/质量门 | 原子写、不覆盖已有文件除非 `--force`、不覆盖源输入；完整测试和 ruff 通过 | 待实现 | 待验证 |

## 夹具计划

- `pdos_si_gamma/`：真实 Si 标量 PDOS 运行，包含 `.dos.dat`（4 列）和 `.pdos.dat`
  （32 个通道）。
- `pdos_o2_spin/`：真实 O₂ 共线自旋 PDOS 运行，包含 `.dos.dat`（6 列）和 `.pdos.dat`
  （16 个自旋通道和自旋附加列）。
- 夹具包含输入、报告、`.dos.dat`、`.pdos.dat`；不提交日志、`.eigen.dat`、密度/波函数/WFC、
  结构或赝势输入。报告中的机器相关路径改为相对路径。
- 夹具来源、输入/输出和校验和在 R1 完成后记录。

## 执行证据

R0 阶段尚无实现测试；R1/R2 完成后在此记录目标测试、完整检查和夹具校验和。
