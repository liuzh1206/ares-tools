# T44-EPC_V1_SYNC 设计

- 状态：进行中（R1）
- 任务：`T44-EPC_V1_SYNC`
- 分支：`feat/epc-v1-sync`
- 基线：`main@09a2a4a`（0.5.0）
- ARES-EPC 基线：`7907333` → `10eba0bd`（v1.0.0，2026-12-30）
- 依据：ARES-EPC `10eba0bd` 的 `src/inputKeys.h`、
  `docs/zh/user/03_reference/keys_*.md`、`outputs.md`、
  `example/03_superconductor/`；[T37-EXTENDED_POSTPROCESS](T37_EXTENDED_POSTPROCESS.md)、
  [T38-EPC_INPUT](T38_EPC_INPUT.md)
- 依赖：`T37-EXTENDED_POSTPROCESS`、`T38-EPC_INPUT`

## 1. 目标

把 ares-tools 的 ARES-EPC 输入键表、生成默认值和 EPC 结果解析同步到 ARES-EPC
v1.0.0。只同步与现有 `epc input`、`EpcInput`、`epc extract/plot` 相关的契约，不增加
计算能力。

## 2. 输入契约

### 2.1 键注册表

ARES-EPC v1.0.0 的 `src/inputKeys.h` 有 88 个注册键（此前 89 个）：

- 改名：
  - `tempRange` → `phononTemperatureRangeK`
  - `dosRange` → `phononDosRangeTHz`
  - `elphNumBands` → `elphBandRange`
  - `elphTemperature` → `elphTemperatureRangeK`
  - `maxNodeMemoryGB` → `maxNodeMemoryGiB`
  - `nonDiagonalWaveCacheMB` → `nonDiagonalWaveCacheMiB`
  - `nonDiagonalRotationCacheMB` → `nonDiagonalRotationCacheMiB`
  - `pawProjectorCacheMB` → `pawProjectorCacheMiB`
  - `pawLeftBatchMB` → `pawLeftBatchMiB`
  - `uvHdf5WriterMaxPackedMBPerRank` → `uvHdf5WriterMaxPackedMiBPerRank`
  - `supercellUvBandBlockMemoryMB` → `supercellUvBandBlockMemoryMiB`
- 删除：`epcSiteSymmetryProjectionMode`、`minSupercellLength`。
- 新增：`saveElphMatrix`（默认 `true`）。
- `elementsName`、`projectEpcSiteSymmetryBandRange`、`kMesh`、`dispDirection`、`qMeshFine`、
  `highSymmetryPathPointsFrac`、`highSymmetryPathPointsSymbol`、
  `phononDosSmearingWidthTHz`、`alpha2FSmearingWidthTHz`、`projectabilityTolerance`、
  `qParallel`、`kParallel`、`uvParallel`、`gParallelHdf5TaskChunkSize`、
  `uvHdf5WriterMaxBlocksPerChunk`、`uvHdf5MatrixChunkRows` 等改为接受 `auto` 或显式值；
  布尔值统一为 `true`/`false`。
- `EPC_INPUT_KEYS` 更新为当前 88 个键；字段注释同步当前含义和值规则。
- `EpcInput.set`、`EpcInput.load` 和 `--set` 都按当前键表校验；旧键（包括被改名和被删除
  的键）直接报错，不静默改名或迁移。`EpcInput.load` 对旧输入给出明确的未知键错误。
- `--set` 仍按原样写出值；`calcType`/`calcMethod`/`calcRun`/`structFile`/`dftCode`/
  `qMesh`/`kMesh`/`superMatrix` 仍由专用选项控制。

### 2.2 生成默认值

`EPC_PROFILE_DEFAULTS` / `EPC_FEATURE_DEFAULTS` / `EPC_METHOD_DEFAULTS` 跟随当前键名和
默认值：

- `phonon`：改用 `phononTemperatureRangeK = [0, 1000, 10]` 和
  `phononDosRangeTHz = "auto"`；存在 `qMesh` 时仍补 `qMeshFine = qMesh`。
- `elph`：改用 `elphBandRange = "all"`；新增 `saveElphMatrix = true`；
  `phononSelfEnergyDoubleDeltaSmearingEV` 改为 `[0.05, 0.5, 0.05]`；
  `alpha2FRangeTHz = "auto"`。
- `calcElphElectronSelfEnergy`：使用 `elphTemperatureRangeK = [50, 300, 50]`。
- Eliashberg 方法默认值不再写入 `scEliashbergSourceBroadeningEV = 0.05`；ARES-EPC 的
  默认是根据输入谱自动选择单一展宽块，显式值仍由用户设置。
- 显式来源、CLI、菜单和 API 值优先；`phononDosSmearingWidthTHz`、
  `alpha2FSmearingWidthTHz`、`highSymmetryPathPoints*`、
  `scEliashbergTemperatureRangeK` 等未列入常用默认表的 `auto` 键仍不自动写入。

## 3. 结果契约

- ARES-EPC v1.0.0 的 `sc_mad_tc.yaml` 和 `sc_mcmillan_tc.yaml` 都使用
  `artifact: sc_tc`，用顶层 `method`（`MAD` / `McMillan`）区分；固定文件名保持不变。
- `EPC_ARTIFACT_NAMES` 将 `epc_sc_mad`、`epc_sc_mcmillan` 都映射到 `sc_tc`；
  `detect_kind` 对 `sc_tc` 根据 `method` 返回 `sc-mad` 或 `sc-mcmillan`。
- `read_dataset`/`read_table` 按 `sc_tc` 的 `entries` 读取，保留当前条目中的
  `omega_2_thz`/`omega_2_k` 等字段；`Dataset.kind` 是文件 artifact `sc_tc`。
- 只接受 v1.0.0 的 `sc_tc` artifact；旧版 `sc_mad_tc`/`sc_mcmillan_tc` artifact 标记
  不再兼容（上游已移除预发布兼容层）。
- 其余 EPC 固定结果文件和读取模型保持当前格式；本任务不新增 `primitive_cell`、
  `supercells`、`supercell`、`displacements`、`ibz_kpoint_map`、`run_summary` 等工作流
  YAML/DAT 结果类型。

## 4. 非目标和边界

- 不新增 EPC 计算类型、结果 kind 或 HDF5/WFC 读取。
- 不运行 ARES-EPC 作为测试步骤；结果夹具使用真实 v1.0.0 示例输出或由真实写入器生成的
  紧凑样本。
- 不复制 ARES-EPC 的完整逐键类型表和科学校验；本包继续只校验当前键名和流程约束。
- 不改变 CLI 子命令、菜单层级和结果固定文件名。

## 5. 验收

- 输入键表和 `tests/fixtures/epc/input_keys.txt` 与 ARES-EPC `10eba0bd` 一致，共 88 个键；
  改名/删除/新增键在生成、加载和 `--set` 路径中行为明确。
- 生成默认值使用新键名和当前默认值，显式值优先；Eliashberg 不再写入过时的
  `scEliashbergSourceBroadeningEV = 0.05`。
- 两个超导 YAML 使用 `sc_tc` 和 `method`，`detect_kind`、提取和绘图都能识别
  `sc-mad`/`sc-mcmillan`。
- 真实夹具、测试、设计/状态/测试记录和用户文档同步；全量 pytest、ruff 和格式检查通过。
