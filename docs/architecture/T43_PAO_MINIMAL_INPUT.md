# T43-PAO_MINIMAL_INPUT 设计

- 状态：已完成（R1–R2）
- 任务：`T43-PAO_MINIMAL_INPUT`
- 分支：`feat/pao-minimal-input`
- 基线：`feat/input-driven-menus@ebe9e72`（含 T42；`main@eb753f9` 为 0.4.2）
- ARES 基线：`ARES2026@feef85f2f`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)、[T24-PAO_PROPERTIES](T24_PAO_PROPERTIES.md)、
  [T41-ARES_IO_SYNC](T41_ARES_IO_SYNC.md)、[T42-INPUT_DRIVEN_MENUS](T42_INPUT_DRIVEN_MENUS.md)
- 依赖：`T24-PAO_PROPERTIES`、`T41-ARES_IO_SYNC`、`T42-INPUT_DRIVEN_MENUS`
- 范围：把 `pao properties` 生成的独立 `ares-pao` 性质输入改成 ARES2026 允许的最小形态：
  `[control]` 含 `prefix`/`outdir` 和默认计算类型 `calculation = "pao"`，加 `[pao]`，
  需要 k 点时再加 `[kpoints]`
- 非目标：改变 `ares pao`/`pao projection`/`pao uv` 的输出；改变 `ares-pao` 的输入读取；
  改变 PAO 结果后处理；新增 PAO 输入字段；运行 ARES/`ares-pao`

## 1. 背景与目标

ARES2026 的 `ares-pao` 输入以 `<outdir>/<prefix>.input.toml` 快照补齐上下文。它最少只需要
`[control]` 的 `prefix`/`outdir` 和 `[pao]`；`[kpoints]` 只在 `pao_bands` 需要能带路径时
读取。当前 `pao properties` 会把来源输入的其他块、`calculation` 和 `[output]` 一起复制过去，
比实际需要多，且可能在目标目录变化后引用错误的 outdir。

本任务让 `build_pao_config`/`generate_pao_config`/`pao properties` 输出最小有效输入：

```toml
[control]
calculation = "pao"
prefix = "si"
outdir = "out"

[pao]
pao_bands = true
# 其他性质任务和参数

[kpoints]
mode = "line"
# 仅 pao_bands 需要时出现
```

## 2. 生成契约

### 2.1 只写三类块

1. `[control]`：写 `prefix`、`outdir` 和默认计算类型 `calculation = "pao"`；不写
   `structure`、`species`、`system`、`electrons`、`output` 等块。
2. `[pao]`：沿用 `merge_pao_properties` 的结果，包含性质任务、性质参数、`pao_sparse`、
   模型变换和来源中未删除的 PAO 键；性质/模型路径按输出文件所在目录重定位。
3. `[kpoints]`：仅当 `[pao] pao_bands = true` 时写出，且必须是 line 路径；其余任务不写
   k 点块。

`ares-pao` 从 `<outdir>/<prefix>.input.toml` 继承结构、赝势、电子态、`[output]` 保存开关
和未被输入覆盖的配置。输出输入不再复制这些块。

### 2.2 prefix/outdir 与路径

- 来源 `control.prefix` 缺省按 ARES 默认 `ares`；`control.outdir` 缺省按 `./`。
- 来源 outdir 相对来源输入文件目录解析；输出写出的 outdir 改为相对输出文件目录的同一实际
  路径（`os.path.relpath`）。这样把 properties 输入放到其他目录时仍指向同一快照/模型。
- `[pao]` 的 `PAO_PATH_KEYS` 继续按来源目录解析后重定位到输出目录。
- `[kpoints]` 不包含文件路径；原样复制有效块。

### 2.3 需要 k 点的判定

`pao_bands = true` 时，优先级如下：

1. 显式 k 点（`pao properties --kpoints` 或 API 的 `kpoints_path`/`kpoints_fragment`）：
   必须是 line 路径，写入输出并覆盖来源/快照；片段文件或直接 k 点源文件受到覆盖保护。
2. 来源输入自带 `[kpoints]`：必须是 `mode = "line"`，否则报错并提示提供 line 路径。
3. 来源输入是 T42 的最小 PAO 输入（有 `prefix`/`outdir`、无 `structure`/`species`）且自身
   没有 `[kpoints]`：从有效快照读取 `[kpoints]`；若为 line，则复制到输出；否则报错。
4. 其他情况（完整来源输入没有 `[kpoints]`，或快照也无 line 路径）：报错，不猜测路径。

显式 k 点只在 `pao_bands = true` 时允许；`pao_bands = false` 时传入会报错，不静默丢弃。
菜单的 `Band k-points` 字段只在选中 `pao_bands` 时出现；来源/快照已有 line 路径时可不设置，
否则必须设置。CLI 的 `--kpoints` 只接受 line 模式或 line 片段文件。

最小输入的判定与快照读取沿用 T42 规则。为避免 `ares/config.py` 反向依赖
`ares/input_state.py`，共享的判定放在 `ares/pao.py` 的 `is_minimal_pao_input`，生成器直接
读取 `<outdir>/<prefix>.input.toml` 的 `[kpoints]`；该读取与
`effective_input_document` 对无自身 k 点层的合并结果一致。

`pao_bands = false` 时不写 `[kpoints]`，即使来源输入有 k 点块。输出输入依赖同一快照中的
k 点（若有）。

### 2.4 覆盖保护

输出文件不能覆盖：

- 来源输入文件；
- 来源文档引用的输入文件（现有 `_guard_derived_output` 规则）；
- 来源 `<outdir>/<prefix>.input.toml` 快照路径（无论当前是否存在）。生成后该快照仍是
  `ares-pao` 的上下文来源，不能被 properties 输入覆盖。
- 显式 k 点片段文件，以及直接 k 点参数引用的路径文件、结构文件。

### 2.5 提示与检查

- 保留来源 projection/U/V 键被丢弃的提示。
- 只对实际写出的块报告未知字段；来源中被丢弃块里的未知字段不再提示。
- `config check`/`AresInput.validate()` 对“没有 `calculation`、有 `pao_bands`、line
  `[kpoints]`”的最小 PAO 输入不再给出“只有 bands/nscf/pao 才能用 line”的错误 warning；
  其他状态保持原规则。
- 生成输入默认写 `calculation = "pao"`；`config check` 对显式 `calculation = "pao"` 或未写
  calculation 的 PAO 性质输入按同一规则接受 line k 点。
- 最小 PAO 输入通常不含 `[[SPEC]]` 和 `control.structure`；本地检查对满足
  `is_minimal_pao_input`（control 有 `prefix`/`outdir`、无 `structure`、无 `species`）的
  输入不报缺 species，由快照提供上下文。其他输入继续要求 species。

## 3. 影响范围

- `src/ares_tools/ares/config.py`：`_prepare_pao_config` 构建最小文档、outdir 重定位、
  k 点来源判定和快照保护。
- `src/ares_tools/ares/config.py`：`_check_task_consistency` 识别最小 PAO 输入。
- `src/ares_tools/ares/pao.py`：共享最小 PAO 输入判定；`ares/input_state.py` 使用同一判定。
- `src/ares_tools/cli/parser.py`、`cli/commands/inputs.py`：`pao properties` 的 `--kpoints`
  和 line k 点参数。
- `src/ares_tools/cli/menu/actions_pao.py`、`actions_config.py`、`state.py`：PAO properties
  表单的 `Band k-points` 字段和来源/快照回退。
- `tests/test_pao_properties.py`、`tests/test_python_input.py`、菜单测试更新为最小形态。
- 设计/指南：T24、T41、T42、USAGE、PYTHON_API、README、发布说明。

## 4. 验收

- 生成输入只有 `control`（calculation/prefix/outdir）、`pao`，且仅在需要时含 `kpoints`。
- 输出 outdir 在目标目录变化时仍指向同一路径；来源缺省 prefix/outdir 使用 ARES 默认值。
- `pao_bands` 的 line k 点/错误路径符合 2.3；普通任务不输出 k 点块。
- 显式 k 点优先级、覆盖保护、非 line 报错和 CLI/菜单输入路径符合 2.3。
- 快照路径受到覆盖保护；PAO 任务、参数、路径重定位和提示保持。
- `AresInput.from_pao_properties().validate().ok` 保持，最小 PAO 输入不触发错误的 line
  warning。
- 最小 PAO 输入在本地检查中不因缺少 `[[SPEC]]` 报错；显式指定 `calculation` 的输入仍按
  原任务规则检查 line k 点。
- `pytest`、`ruff check .`、`ruff format --check .` 全绿，文档与实现一致。
