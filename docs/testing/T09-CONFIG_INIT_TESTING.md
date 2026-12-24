# T09-CONFIG_INIT 测试矩阵

- 当前阶段：R1（待开始）
- 设计：[T09-CONFIG_INIT 设计](../architecture/T09_CONFIG_INIT.md)
- 状态：[T09-CONFIG_INIT 状态](../implementation-notes/T09-CONFIG_INIT_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| CFI-A1 | CLI/必需参数 | `--task`、`--structure`、重复 `--species`、`--pseudo-dir`；缺失/重复/格式错误明确失败 | 待实现 | 待验证 |
| CFI-A2 | 结构/物种/路径 | 结构可读、标签一一对应、不猜赝势；`STRUCT`/`PPDIR` 相对输出 TOML，PSEUDO 相对 PPDIR | 待实现 | 待验证 |
| CFI-A3 | 任务/前缀/输出目录 | `CALC` 映射 scf=0/relax=5/vc-relax=6/md=7；默认/覆盖 `PREFIX`、`OUTDIR`；`md` 警告 | 待实现 | 待验证 |
| CFI-A4 | 自旋/SOC/磁化 | `--nspin 1|2|4`、`--lspinorb`、`--starting-magnetization`、`--spin-angle`；条件校验和写入 `NSPIN/MAG/ANGLE1/ANGLE2/LSPINORB` | 待实现 | 待验证 |
| CFI-A5 | XC/hybrid | `--input-dft` 名称/编号/数字对、`--xc-backend`；输出 `DFT/XCBACK` 按数字/名称规则；不生成 `[ADV.EXX]` | 待实现 | 待验证 |
| CFI-A6 | vdW | 默认输出 `VDWCORR=0`；接受 `none` 和 D3/D3M recipe（2..9）；不支持 D2；不生成旧 `VDW` | 待实现 | 待验证 |
| CFI-A7 | DFT+U/V | 物种/原子级 Hubbard、`U/J`、`DFTUON/FORM/UTPROJ/VPAIRS`；U/J/原子/物种校验；V file 不解析科学内容 | 待实现 | 待验证 |
| CFI-A8 | 输出安全 | 默认 `ares.toml`、`--force`、原子写入、不覆盖源结构、失败无半成品 | 待实现 | 待验证 |
| CFI-A9 | 质量门/ARES | 完整测试、ruff、文档；生成配置可被 ARES 解析/准备检查（能提供时） | 待实现 | 待验证 |

## 夹具计划

- 复用 T03 的 `tests/fixtures/structures/` 有效 cell，必要时新增小型 ares.cell 夹具。
- 配置生成测试使用临时目录；不写回源结构和已有输入。
- 真实 ARES 准备检查仅在可用时记录命令与结果，不把 ARES 加入默认测试依赖。
- 夹具/输入来源和命令在 R1 完成后记录。

## 执行证据

R0 阶段尚无实现测试；R1/R2 完成后在此记录目标测试、完整检查、生成配置示例和 ARES 准备验证。
