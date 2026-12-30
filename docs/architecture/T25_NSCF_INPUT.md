# T25-NSCF_INPUT 设计

- 状态：已完成（R2）
- 任务：`T25-NSCF_INPUT`
- 依据：[任务拆分](TASKS.md)、[T10-CONFIG_DERIVE](T10_CONFIG_DERIVE.md)、
  [T22-OPTICS_INPUT](T22_OPTICS_INPUT.md)、ARES2026 输入规范与现有 SCF 夹具
- 范围：用独立的 `nscf` 命令/菜单取代 `config derive` 的固定势输入生成，覆盖
  `nscf`、`bands`、`dos`、`pdos`、`optics` 五种 calculation
- 非目标：运行 ARES、解析结果、改变 `config init`/`config check`/`config apply`、
  bands/DOS 提取和绘图命令

## 1. 入口与命名

CLI：

```text
arestools nscf --from SCF.toml
               [--task nscf|bands|dos|pdos|optics]   # 默认 nscf
               [--kpoints FILE_OR_MODE]              # 片段或直接 k 点模式
               [--grid NX NY NZ | --spacing VAL | --generators TEXT |
                --points FILE | --path TEXT | --path-file FILE |
                --npoints N | --auto-path | --pbc PX PY PZ]  # 直接模式参数
               [--nbnd N]
               [--attach-pao] [PAO 直接选项]         # 仅 nscf
               [--optics-file FILE | --optics-omega-max HA
                --optics-npoints N --optics-broadening HA]  # 仅 optics
               [-o FILE] [--force] [--dry-run]
```

输出默认是 `<task>.toml`。菜单顶层顺序：

1. `SCF/relax input generation`
2. `NSCF / PAO input generation`
3. ARES-EPC input generation
4. Structure editing
5. Run inspection
6. Bands extraction / plotting
7. DOS/PDOS extraction / plotting
8. PAO results extraction / plotting
9. Optics extraction / plotting
10. ARES-EPC results
11. Configuration check / apply
12. Help
13. Version

第 1 项保留 `scf`/`relax`/`vc-relax`/`md` 的 `config init` 流程；第 2 项用
Calculation 选择 `nscf`/`bands`/`dos`/`pdos`/`optics`。`config derive` 的 CLI 和菜单
入口全部移除；`config check` 与 `config apply` 保留在 Configuration check / apply。
k 点片段是补充入口：菜单和 CLI 都能直接生成 k 点，不要求用户先准备片段文件。

## 2. 输入规则

- `--from` 必须是 SCF 输入；所有固定势任务不覆盖结构、赝势、XC、nspin、cutoff、FFT
  网格。目标写 `control.startingpot = file`，不继承源 `[OUT]`；目标按任务写自己的
  `[OUT]` 基础（`nscf` 保留本征值、`bands` 写 `SAVEBANDS`、`dos`/`pdos` 写 `SAVEDOS`、
  `optics` 写 `SAVEOPTICS` 且不写 `SAVEEIG`）。`[SYS]`/`[ELEC]`/`[SYMMET]` 缺失的基础
  字段会补齐（symmetry 默认 true，hybrid 默认 false），源 `[CTRL]` 中的 `FORCES`/`STRESS`
  会从固定势目标移除。
- `--task nscf` 需要设置 k 点，但允许全部模式；`--task bands` 必须有 line 或 explicit
  k 点。可以直接用 `--kpoints MODE` 加对应参数生成，也可以用 `--kpoints KPTS.toml`
  片段（片段是补充入口）。
- `dos`/`pdos`/`optics` 默认使用源 SCF 的 k 点采样，也可用直接 mode 或片段覆盖。
- 直接 k 点参数只在 `--kpoints MODE` 时有效；片段路径与直接参数不能混用。
- `--nbnd` 可选，写入目标 `[SYS] NBND`。`--attach-pao` 时它是 PAO 目标 NBND 的显式值。
- `--attach-pao` 和直接 PAO 选项只用于 `nscf`；任何 PAO 选项也隐含附加。
- `optics` 生成 `CALC = 11` 的独立固定势任务输入；`[OPT]` 的 `omega_max`、`npoints`、
  `broadening` 以 Hartree 写入（源/CLI 未给时补 ARES 默认值），不能写 `SAVEEIG`。它不是
  在 SCF/NSCF 上增加开关，也不是 PAO 的 `pao_optics`。
- 来源检查、k 点限制、源态约束、PAO 附加和 optics 约束复用现有配置派生内部逻辑。

## 3. 菜单 NSCF 表单

状态化表单字段：

1. Calculation（nscf/bands/dos/pdos/optics）
2. Source SCF input
3. K-points（直接设置 mode 和参数；nscf/bands 必填，只有 bands 需 line/explicit；
   dos/pdos/optics 可选）
4. Output config（默认 `<task>.toml`）
5. NBND（可选）
6. Overwrite output
7. Attach PAO block（仅 nscf）
8. PAO settings（仅 nscf 且 Attach PAO = yes）
9. Optics settings（仅 optics）
10. Create input

表单保留 `Current settings`，命令失败后留在当前表单并保留设置，成功后才退出；打印等价
CLI argv。缺少来源或 k 点时在表单内显示错误并指出对应编号。生成前显示最终命令和
dry-run 预检 warning，确认默认值按 T20 的规则：有 warning 时 `[y/N]`，无 warning 时
`[Y/n]`；warning 不阻断生成。当前表单字段和摘要按 T20 的状态颜色显示。

Source SCF 选定后，菜单只读取并自动填入菜单可修改的 K-points 和 NBND；自动读到的值
保持默认色，用户手动修改后才显示绿色。结构、赝势、XC、nspin、cutoff、FFT grid 等菜单
不能修改的源态参数不显示，但生成的输入必须保留，并按生成器的规则写成大写名称。
Calculation 为 `bands` 时，选定 Source SCF 后 K-points 字段和摘要都显示 warning 黄色。
即使源里能读到 line 路径，也要用户手动设置 line/explicit 后才变成绿色。

## 4. 兼容与移除

- `config derive` CLI/菜单入口全部删除，不做兼容保留。
- `nscf` 是固定势输入生成的唯一入口；`bands`、`dos`、`pdos`、`optics` 的输入生成
  不再通过 `config derive`。
- `config init`、`config check`、`config apply` 保持。
- 原 `tests/test_config_derive_cli.py` 不再适用；内部 `derive_config` 仅作为
  `nscf`/PAO 输入生成的实现细节，不再公开为 CLI。

## 5. 测试与验收

- `nscf` CLI：SCF→NSCF、`--task` 五种类型、直接任意模式 k 点和片段补充输入、
  默认输出、`--nbnd`、`--force`、`--dry-run`、固定势来源与源态约束。
- `dos` 无 k 点时复用源网格。
- `optics`：直接参数和 fragment、`[OPT]` 字段单位、无 `SAVEEIG`、非 optics 拒绝。
- `nscf --attach-pao`：PAO 块和直接 PAO 选项。
- 菜单：顶层第 1/2 项名称与顺序、NSCF 表单默认/直接 k 点/PAO 附加/optics/失败保留设置、
  等价 argv、确认与 warning 预检。
- 原有 `tests/test_config_derive.py` 内部语义测试继续；CLI `config derive` 测试删除。
- 全量 pytest、ruff check、ruff format --check。
