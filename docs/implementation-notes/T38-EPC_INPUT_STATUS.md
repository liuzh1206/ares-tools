# T38-EPC_INPUT 实现状态

- 状态：已完成
- 任务：`T38-EPC_INPUT`
- 设计：[T38_EPC_INPUT](../architecture/T38_EPC_INPUT.md)

## 当前结果

- 新增 `ares/epc.py`：89 个 ARES-EPC 键的清单、`EpcInput`（`load`/`from_ares`/
  `from_superconductor`/`set`/`write`/`copy`）、`build_epc_input`、
  `default_epc_method` 和 `default_epc_output`。
- 新增 `epc input` CLI：从 ARES TOML 源生成 `phonon`/`elph` 控制输入，不依赖 ARES-EPC
  运行时；`superconductor` 无需源文件。
- 顶层菜单新增 `3. ARES-EPC input generation`，提供状态化表单；`ARES-EPC results` 仍然只
  包含 EPC 结果提取/绘图。
- ARES-EPC 的 89 个键都可以通过 `--set` 传入；核心工作流键有专用选项和约束。
- `EPC_PROFILE_DEFAULTS` 为 phonon/elph/superconductor 写入常用默认配置，并默认打开 phonon
  热力学/DOS/能带和 elph lambda/alpha2F/phonon self-energy；diagonal phonon 不自动打开需要
  `qMeshFine` 的热力学/DOS。
- 功能/方法开关会补齐缺失的基础默认参数：`EPC_FEATURE_DEFAULTS`/`EPC_METHOD_DEFAULTS`
  覆盖 phonon 热力学/DOS、elph lambda/alpha2F/自能、Eliashberg 方法。

## 阶段

| 阶段 | 范围 | 状态 |
| --- | --- | --- |
| R0 | 设计、键清单、输入模型、测试计划和边界 | 已完成 |
| R1 | `ares/epc.py`、`epc input` CLI 和输入模型测试 | 已完成 |
| R2 | 顶层 `ARES-EPC input generation` 菜单和菜单测试 | 已完成 |

## 边界

- 目前只支持 `dftCode=ares`。VASP/QE/ACNN 的源文件和 `dftCode` 不在本任务范围。
- 支持通过 `EpcInput.load()` 读取已有 ARES-EPC 输入后修改；输出文件仍按覆盖保护规则写出。
- 不复制 ARES-EPC 的完整逐键默认值和科学校验；只写按 `calcType` 选择的常用默认配置和
  启用功能/方法的基础默认参数，并校验本包使用的流程约束。
- 从 EPC 输入生成 ARES 超胞/位移输入是 ARES-EPC preprocess 的职责，不在本包内。
- 不运行 ARES-EPC，不读取 EPC HDF5；结果后处理继续由 T37 负责。
