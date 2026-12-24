# T14-KPOINTS_AUTO 测试

- 任务：`T14-KPOINTS_AUTO`
- 当前阶段：R0（进行中）
- 设计：[T14-KPOINTS_AUTO 设计](../architecture/T14_KPOINTS_AUTO.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| KPA-A1 | ASE 结构转换与路径 | 待实现 | 待验证 |
| KPA-A2 | 1D/2D/3D 与 `--pbc` | 待实现 | 待验证 |
| KPA-A3 | 多字符标签与多段 warning | 待实现 | 待验证 |
| KPA-A4 | CLI、输出和源保护 | 待实现 | 待验证 |
| KPA-A5 | 错误与质量门 | 待实现 | 待验证 |

## 夹具计划

- 使用临时 `ares.cell` 文本构造 3D cubic、2D square/hex、1D line 和 monoclinic 结构，不伪造
  ARES 运行输出。
- 真实 ASE 作为运行时后端；测试记录安装版本，不调用 ARES。
- 覆盖：
  - ASE 默认路径、标签和节点坐标；
  - `--pbc` 默认/2D/1D、非法值、全零；
  - 多段路径 warning、非默认 pbc warning；
  - CLI stdout/文件、`--force`、结构源保护；
  - 自动/手动路径互斥、非 line 使用、缺结构/`npoints`。

## 执行证据

R0 只完成设计；R1/R2 完成后补目标测试、完整检查、ASE 版本和输出样例。
