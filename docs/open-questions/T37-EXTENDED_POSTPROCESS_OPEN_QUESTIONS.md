# T37-EXTENDED_POSTPROCESS 待确认项

- 状态：已决定
- 依据：[T37-EXTENDED_POSTPROCESS](../architecture/T37_EXTENDED_POSTPROCESS.md)

## 已决定

- 本轮只提交设计，不实现命令；后续按 R1 原生光学、R2 PAO、R3 EPC 推进。
- PAO 只处理文本结果，不读取 `.pao.json`、`.pao.*.tb`、`.pao.hr.dat` 等模型/基组表。
- EPC 只处理文本和 YAML，HDF5 交给 `ares-epc-tools`；不增加 h5py 依赖。
- YAML/frontmatter 使用标准库子集读取器，不增加 PyYAML 依赖。
- 新结果家族沿用 T36 的 `resolve_data_source` 和 `--file` 规则；PAO 使用 prefix，
  EPC 使用固定文件名，不另建搜索规则。
- R1–R3 不新增菜单入口；R4 接入结果菜单。后续按用户要求调整布局：PAO 结果处理是
  `PAO results extraction / plotting` 一级入口并放在 DOS 处理下面，PAO 输入生成放回
  `NSCF / PAO input generation` 菜单；optics 留在顶层，EPC 结果留在 `ARES-EPC results`；菜单
  编号随布局调整。
- 新结果家族暂不增加 `.dat` 或 `--wide` 输出。

无未决问题。
