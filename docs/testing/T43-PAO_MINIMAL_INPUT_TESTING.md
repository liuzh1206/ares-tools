# T43-PAO_MINIMAL_INPUT 测试矩阵

- 任务：`T43-PAO_MINIMAL_INPUT`
- 基线：`feat/input-driven-menus@ebe9e72`；ARES2026 `feef85f2f`
- 设计：[T43-PAO_MINIMAL_INPUT](../architecture/T43_PAO_MINIMAL_INPUT.md)

## 验收行

| ID | 场景 | 检查/证据 | 状态 |
| --- | --- | --- | --- |
| GEN-A1 | 最小生成形态 | 输出只有 control(prefix/outdir)、pao；无 calculation/output/system/structure/kpoints（非 bands） | 通过 |
| GEN-A2 | outdir/prefix | 来源默认和显式 prefix/outdir；输出放在其他目录时 outdir 重定位到同一实际路径 | 通过 |
| GEN-A3 | k 点判定 | `pao_bands` 时来源 line kpoints 复制；非 line/缺失报错；最小来源从快照读取 line；非 bands 不写 kpoints | 通过 |
| GEN-A4 | 快照保护 | 输出路径等于 `<outdir>/<prefix>.input.toml` 时拒绝 | 通过 |
| GEN-A5 | PAO 内容和重定位 | 任务、参数、默认值、pao_sparse/模型变换和 PAO 路径重定位保持 | 通过 |
| GEN-A6 | 最小输入检查 | `config check`/`AresInput.validate()` 接受无 calculation、无 species 的 pao_bands line 输入，不产生错误 warning | 通过 |
| DOC-A1 | 文档 | T24/T41/T42、USAGE、PYTHON_API、README/PYPI_README、发布说明一致 | 通过 |
| VER-A1 | 全量验证 | `pytest`、`ruff check .`、`ruff format --check .` | 通过（1114 passed） |

## 基线风险

- ARES2026 的最小输入以快照和 `<prefix>.json` 为上下文；测试只能验证本工具生成的文本、路径
  和守卫，不能代替真实 `ares-pao` 运行。真实运行夹具沿用 T41 的来源记录。
- 来源最小输入的快照读取依赖 T42 的 `AresInputState` 快照分层规则。
- 多数现有 `pao properties` 测试断言旧完整文档，需要按最小契约更新；PAO 内容测试保持。

## 基线失败

R0 时现有 `pao properties` 测试按旧完整文档断言；R1 已把断言更新为最小形态并新增快照
line 路径、outdir 重定位、快照覆盖、未知字段提示和本地检查测试。
