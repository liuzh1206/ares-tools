# T41-ARES_IO_SYNC 测试矩阵

- 任务：`T41-ARES_IO_SYNC`
- 基线：`main@eb753f9`，ARES2026 `feef85f2f`
- 设计：[T41-ARES_IO_SYNC](../architecture/T41_ARES_IO_SYNC.md)

## 验收行

| ID | 场景 | 检查/证据 | 状态 |
| --- | --- | --- | --- |
| INP-A1 | 删除 PAO 模式/输出键 | 词表、注释、CLI、生成输入和配置检查均无 `pao_mode`/`pao_output`；`--pao-output` 被拒绝；旧来源报迁移错误 | 待实现 |
| INP-A2 | FFT 并行字段 | `FFTYRANKS`/`FFTGROUPS`/`FFTSPLIT2D` 可读写；`fft_split_2d` 接受布尔/1/0 并输出布尔 | 待实现 |
| INP-A3 | 路径重定位 | 派生输入对 `read_restart`/`read_rho`/`read_wfc` 显式路径和 PAO 路径做输入目录→输出目录重定位；`auto`/`optional` 保持字面量 | 待实现 |
| INP-A4 | 入口与来源 | `nscf --attach-pao` 空 PAO 表；`properties` 从 `calculation=pao` 或带 `[PAO]` 组装表生成 files 输入且无模式；旧键/来源 files 工作被拒绝 | 待实现 |
| INP-A5 | PAO bands 路径 | `properties --pao-bands` 在输出输入缺少 line `[kpoints]` 时报错 | 待实现 |
| OUT-A1 | 新 bands node | ARES2026 `# node 1 G`/`# node 5` 可读，旧 tab node 可读；标签为空的处理正确 | 待实现 |
| OUT-A2 | PAO manifest 列头 | tab 分隔 `# column\t...` 可读；旧空格形式仍可读 | 待实现 |
| OUT-A3 | 新产物分类/前缀 | `.input.toml`、`.pao.log`、`.pao.json` 分类正确；outdir 扫描不误报 `prefix.pao` | 待实现 |
| DOC-A1 | 文档/设计 | T23/T24/T27、USAGE、设计、发布说明和任务状态同步；无 `pao_mode` 当前契约残留 | 待实现 |
| VER-A1 | 全量验证 | `pytest`、`ruff check .`、`ruff format --check .` | 待实现 |

## 基线风险

- ARES2026 新格式没有可直接复用的本包真实运行夹具；R2 的格式证据来自 ARES2026
  `crates/ares-io/src/spectrum/tables.rs`、`crates/ares-pao-cli/src/pao_spectrum/pdos.rs`
  和对应单元测试，并保留旧 tab 夹具回归。
- 最小/分层 PAO 输入、`.pao.log` 内容、`.pao.json` 模型解析不在本任务验收内。

