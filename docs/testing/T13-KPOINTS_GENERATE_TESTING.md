# T13-KPOINTS_GENERATE 测试

- 任务：`T13-KPOINTS_GENERATE`
- 当前阶段：R0（进行中）
- 设计：[T13-KPOINTS_GENERATE 设计](../architecture/T13_KPOINTS_GENERATE.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| KPG-A1 | 手动 line 路径 | 待实现 | 待验证 |
| KPG-A2 | gamma/automatic/spacing/explicit | 待实现 | 待验证 |
| KPG-A3 | reduced | 待实现 | 待验证 |
| KPG-A4 | 输出与安全写入 | 待实现 | 待验证 |
| KPG-A5 | CLI 与错误 | 待实现 | 待验证 |
| KPG-A6 | `config check` reduced 同步 | 待实现 | 待验证 |
| KPG-A7 | 质量门 | 待实现 | 待验证 |

## 夹具计划

- 使用临时文本文件和临时 k 点文件，不伪造 ARES 运行夹具；显式点的 ARES 语义来自
  `INPUT_REFERENCE.md` 的 `mode=explicit` 约束。
- `reduced` 的字段和校验语义来自 ARES `crates/ares-io/src/kpoints.rs` 与
  `crates/ares-io/src/config/codes.rs`；测试不调用 ARES。
- 覆盖：
  - 六种模式成功输出；
  - 自动网格、间距、显式权重和 reduced 生成矩阵的非法值；
  - 手动路径标签、无标签、相邻节点重合、断点；
  - 模式专属参数混用；
  - stdout、文件、覆盖保护、源文件保护；
  - `config check` reduced 的正例和负例。

## 执行证据

R0 只完成设计；R1/R2 完成后补目标测试、完整检查和输出样例。
