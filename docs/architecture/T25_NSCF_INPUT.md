# T25-NSCF_INPUT 设计

- 状态：进行中（R0）
- 任务：`T25-NSCF_INPUT`
- 依据：[任务拆分](TASKS.md)、[T10-CONFIG_DERIVE](T10_CONFIG_DERIVE.md)、
  ARES2026 输入规范与现有 SCF 夹具
- 范围：把 NSCF 输入生成从 `config derive` 的通用任务选择中独立出来，提供顶层
  `arestools nscf` 命令和第二个菜单入口
- 非目标：移除 `config derive --task nscf` 兼容路径、运行 ARES、解析 NSCF 结果、
  bands/DOS/PDOS/optics 输入生成、其他任务菜单重排以外的功能变化

## 1. 入口与命名

CLI：

```text
arestools nscf --from SCF.toml --kpoints KPTS.toml
               [--nbnd N] [--attach-pao] [PAO 直接选项]
               [-o nscf.toml] [--force]
```

菜单顶层顺序更新为：

1. `SCF/relax input generation`
2. `NSCF input generation`
3. Structure editing
4. Run inspection
5. Bands
6. DOS/PDOS
7. Create from existing config / check / apply
8. PAO input generation
9. Help
10. Version

第 1 项原来的 `Input file generation` 名称收窄为 `SCF/relax input generation`（覆盖
scf/relax/vc-relax/md），第 2 项为独立的 `NSCF input generation`。`config derive
--task nscf` 保留兼容，但不再是该能力的主入口。

## 2. NSCF 生成规则

- `--from` 必须是 SCF 输入；固定势目标继续使用源 SCF 的结构、赝势、XC、nspin、
  cutoff 和 FFT 网格。
- `--kpoints` 必填，只接受 line 或 explicit k 点片段；不能默认复用 SCF 网格。
- 目标写 `control.calculation = nscf`、`control.startingpot = file`，不继承源 `[OUT]`。
- `--nbnd` 可选，写入目标 `[SYSTEM] NBND`。
- `--attach-pao` 可选，附带的后面的直接 PAO 选项沿用 T23 规则；任何 PAO 选项也隐含附加。
- 不提供结构、赝势、XC、nspin、cutoff 或 FFT 网格覆盖选项。
- 来源检查、k 点限制、输出约束和 PAO 附加校验复用现有 `build_derived_config` 逻辑。

## 3. 菜单 NSCF 表单

状态化表单字段：

1. Source SCF input
2. K-point fragment (required)
3. Output config (default `nscf.toml`)
4. NBND (optional)
5. Attach PAO block
6. PAO settings（仅在第 5 项为 yes 时出现）
7. Overwrite output
8. Create NSCF input

表单保留 `Current settings`，命令失败后留在当前表单并保留设置，成功后才退出；打印等价
CLI argv。缺少 SCF 或 k 点片段时在表单内显示错误，并指出对应编号。

## 4. 兼容与隔离

- `config derive --task nscf` 及其 PAO 附加路径继续保留，供现有脚本和高级参数使用。
- 新入口只生成 NSCF，不扩展到 bands/DOS/PDOS/optics 或 PAO 三阶段。
- NSCF 的 PAO 附加与 PAO 三阶段共用直接 PAO 选项，不引入 PAO 片段。

## 5. 测试与验收

- `nscf` CLI：SCF→NSCF、line/explicit k 点、`--nbnd`、默认输出、`--force`。
- 固定势约束：非 SCF 来源、缺 k 点、非法 k 点模式、拒绝源态覆盖。
- PAO 附加：`--attach-pao` 和直接 PAO 选项生成 `[PAO]`。
- 菜单：顶层第 1/2 项名称与位置、NSCF 表单状态保留、失败重试、等价 argv 和 PAO 附加。
- 原有 `config derive --task nscf` 测试继续通过，作为兼容路径。
- 全量 pytest、ruff check、ruff format --check。
