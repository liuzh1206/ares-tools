# T44-EPC_V1_SYNC 开放问题

- 任务：`T44-EPC_V1_SYNC`
- 基线：`main@09a2a4a`（0.5.0）；ARES-EPC `10eba0bd`（v1.0.0）

## T44-OQ-01：旧超导 artifact 是否继续兼容

- 问题：ARES-EPC v1.0.0 把 MAD/McMillan 结果统一为 `artifact: sc_tc` + `method`，
  是否还要接受旧的 `sc_mad_tc`/`sc_mcmillan_tc` artifact。
- 备选：只接受 v1.0.0 `sc_tc`；或同时接受旧 artifact 作为读取兼容。
- 决定：只接受 v1.0.0 `sc_tc`。旧 artifact 标记按不支持的结果明确报错；测试夹具改用
  v1.0.0 真实输出。
- 理由：ARES-EPC v1.0.0 已移除预发布兼容层；ares-tools 当前结果契约跟随上游，避免把
  旧 artifact 当成当前格式的一部分。
- 影响：`results/epc.py`、超导测试夹具和 T37/T44 文档。

## T44-OQ-02：改名/删除的 EPC 输入键如何处理

- 问题：`tempRange`、`dosRange`、`elphNumBands`、`elphTemperature`、内存单位 `*MB` 等
  旧键是否在加载或生成时自动映射到新键。
- 备选：自动改名迁移；或只接受当前键并报错。
- 决定：只接受当前 88 个键；`EpcInput.set`、`EpcInput.load` 和 `--set` 遇到旧键直接
  报错，不自动改名，也不静默写成 ARES-EPC 会拒绝的输入。
- 理由：上游已更改键名和单位语义，自动迁移无法覆盖旧值含义；显式报错更符合当前输入
  契约。
- 影响：`ares/epc.py`、`tests/test_epc_input.py`、T38/T44 文档。

## T44-OQ-03：`auto` 默认值是否显式写入

- 问题：ARES-EPC v1.0.0 的一些键默认是字面 `auto`；已经列入生成器默认表的
  `phononDosRangeTHz`、`alpha2FRangeTHz` 是否继续显式写出。
- 备选：省略这些键，或写出当前文档默认值 `auto`。
- 决定：保留现有“为已列入默认表的键写当前默认值”的规则，把旧数值哨兵改成 `auto`；
  `qMeshFine` 仍按 `qMesh` 填写；未列入常用默认表的其他 `auto` 键仍不写入。生成器
  不猜测 ARES-EPC 计算出的自动数值。
- 理由：与既有输入生成行为连续，同时使用当前 ARES-EPC 接受的 `auto` 写法；显式值仍
  优先。
- 影响：`ares/epc.py`、T38/T44 默认值表。

## T44-OQ-04：`saveElphMatrix` 默认值

- 问题：新增的 `saveElphMatrix` 默认 `true` 是否写入 elph 输入。
- 决定：写入 `saveElphMatrix = true`，与现有 `saveForceConstants`、`savePhononFreq` 等
  默认真值开关一致；用户显式 `false` 覆盖。
- 影响：`EPC_PROFILE_DEFAULTS`、测试和 T38/T44 文档。

## T44-OQ-05：是否增加新工作流结果类型

- 问题：ARES-EPC v1.0.0 新增 `primitive_cell.yaml`、`supercells.yaml`、`supercell.yaml`、
  `displacements.dat`、`ibz_kpoint_map.dat`、`ares_epc_run_summary.yaml` 等内部工作流
  文件，是否加入 `epc extract/plot`。
- 决定：本任务不增加；继续只支持 T37 注册的 14 个 EPC 结果 kind，聚焦当前已有接口的
  兼容同步。
- 影响：T37/T44 的范围和非目标；后续如需支持这些文件，单独建任务。

无未决问题。
