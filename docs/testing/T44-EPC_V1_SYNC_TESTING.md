# T44-EPC_V1_SYNC 测试矩阵

- 状态：进行中
- 任务：`T44-EPC_V1_SYNC`
- 设计：[T44_EPC_V1_SYNC](../architecture/T44_EPC_V1_SYNC.md)
- 基线：`main@09a2a4a`（0.5.0）；ARES-EPC `7907333` → `10eba0bd`（v1.0.0）

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| T44-A01 | 输入键注册表 | `EPC_INPUT_KEYS` 与 `tests/fixtures/epc/input_keys.txt` 一致，共 88 个当前键 | `test_epc_input_key_registry_matches_ares_epc_manifest` | 待执行 |
| T44-A02 | 旧键拒绝 | 改名/删除键在 `EpcInput.set`、`EpcInput.load` 和 `--set` 中报错；不静默迁移 | `test_epc_input_rejects_removed_or_renamed_keys`、`test_epc_input_load_rejects_removed_keys` | 待执行 |
| T44-A03 | 生成默认值 | phonon/elph 常用和功能默认值使用新键名/默认值；`saveElphMatrix` 和 `elphBandRange` 生效；显式值优先 | `test_epc_input_phonon_profile_defaults`、`test_epc_input_elph_profile_defaults`、`test_epc_input_feature_defaults_for_phonon`、`test_epc_input_feature_defaults_for_elph`、`test_epc_input_profile_keeps_explicit_overrides` | 待执行 |
| T44-A04 | Eliashberg 默认值 | 不再写入 `scEliashbergSourceBroadeningEV = 0.05`，由 ARES-EPC 按输入谱自动选择或用户显式设置 | `test_epc_input_eliashberg_defaults` | 待执行 |
| T44-A05 | `sc_tc` 结果解析 | 从真实 v1.0.0 夹具读取 `sc_mad_tc.yaml`/`sc_mcmillan_tc.yaml`，保留 `omega_2_*` 等条目字段 | `test_reads_generic_entries_and_scalar_yaml`、`test_detects_epc_result_kinds` | 待执行 |
| T44-A06 | 超导结果识别与绘图 | `detect_kind` 按 `method` 返回 `sc-mad`/`sc-mcmillan`；固定文件名提取与绘图仍可用 | `test_epc_plot_each_result_kind`、`test_epc_plot_detects_sc_tc_from_file` | 待执行 |
| T44-A07 | 文档与质量门 | 设计/状态/测试记录与用户文档同步；完整 pytest、ruff check、ruff format 通过 | 下方执行证据 | 待执行 |

## 夹具来源

- ARES-EPC `10eba0bd` 的 `example/03_superconductor/elph_alpha2f.dat`、
  `elph_total_lambda.yaml`：真实算例输入。
- `sc_mad_tc.yaml`、`sc_mcmillan_tc.yaml`：在临时目录复制 ARES-EPC
  `example/03_superconductor/` 后，分别用 `calcMethod = "MAD"` 和 `"McMillan"` 输入运行
  `src/ares-epc` 得到；输出为 `artifact: sc_tc`，保留真实条目字段。
- `input_keys.txt`：从 ARES-EPC `10eba0bd` 的 `src/inputKeys.h` 提取当前 88 个键名。
- 其他 EPC 结果文件继续沿用既有真实/文档格式夹具；本任务不新增内部工作流文件夹具。

## 基线

- 变更前 ARES-EPC 键清单为 89 个；旧默认包含 `tempRange`、`dosRange`、`elphNumBands`、
  `elphTemperature` 等键。
- 变更前超导 YAML 使用 `artifact: sc_mad_tc` / `sc_mcmillan_tc`；ARES-EPC v1.0.0
  使用 `artifact: sc_tc` + `method`。

## 执行证据

- 待 R1 完成后填写。
