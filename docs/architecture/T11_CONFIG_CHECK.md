# T11-CONFIG_CHECK 设计

- 状态：已完成（R2）
- 任务：`T11-CONFIG_CHECK`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 5.6 节、[软件架构](SOFTWARE_ARCHITECTURE.md)第 5.4 节、
  [任务拆分](TASKS.md)
- 范围：`config check` 的本地配置检查、文本/JSON 输出和退出码
- 非目标：不运行或调用 ARES，不读取结构/赝势，不检查源态匹配、截断收敛、FFT 网格收敛、
  特征值或求解器能力；不使用 ASE 或 `matplotlib`
- 用户决定：保持本地检查；第一版不提供 `--with-ares`，不把 ARES 作为运行时或测试依赖

## 1. CLI

```text
arestools config check [FILE] [--json]
```

- `FILE` 省略时默认当前目录 `ares.toml`。
- 文件不可读或不是文件：按 I/O 错误处理，stderr，退出码 5。
- TOML 语法或词表错误：形成检查错误报告，退出码 3。
- 检查发现错误：退出码 3；只有警告或没有问题：退出码 0。
- 只读，不写文件；不修改源配置。

文本输出（stdout）：

- 无问题时：`OK: <abs-path>`。
- 有问题时，每项一行：`ERROR [code] path: message` 或
  `WARNING [code] path: message`；有 hint 时下一行 `  hint: hint`；最后一行
  `error(s): N, warning(s): M`。

`--json` 输出（stdout，UTF-8 JSON）：

```json
{
  "schema": 1,
  "file": "/abs/path/ares.toml",
  "ok": true,
  "errors": [
    {
      "code": "missing_key",
      "path": "species[0].label",
      "message": "species label is required",
      "hint": "set LABEL"
    }
  ],
  "warnings": [
    {
      "code": "unknown_field",
      "path": "future.value",
      "message": "field is not recognized by the current ARES vocabulary",
      "hint": null
    }
  ]
}
```

- 顶层字段固定为 `schema`、`file`、`ok`、`errors`、`warnings`；`schema` 使用
  `CONFIG_CHECK_SCHEMA = 1`。
- 每个 issue 固定为 `code`、`path`、`message`、`hint`；无 hint 时写 `null`。
- `ok` 仅表示 `errors` 为空；警告不使 `ok` 变 false。
- 列表顺序按检查遍历顺序稳定；不排序改写路径。`file` 使用绝对路径。

## 2. 输入与词表

1. 用现有 `config.load` 读取，复用 TOML、UTF-8、名称作用域、同表大小写冲突、枚举编号、
   布尔值和 `input_dft` 规则。
2. `load` 抛出的 `InputError` 转为一条 `code = "invalid_input"`、`path = "$"` 的错误，
   保留 message 和 hint；不另行猜测错误位置。
3. `FileIOError` 不转为检查报告，按 I/O 错误退出 5。
4. 未知字段不报错：逐路径生成 `code = "unknown_field"` 警告；仍继续其余检查。
5. 未识别的未来字段保留其原路径，不因本检查被删除或改写。

## 3. 必需项

- `[[SPEC]]` 必须存在且非空；每种物种必须有非空字符串 `label` 和非空字符串 `pseudo`。
- 物种 `label` 在同一配置中必须唯一。
- `[KPTS]` 若存在，必须写 `mode`；不同 mode 的必需字段见第 4 节。
- `[ADV.DFTU]` 若 `enable = true`，必须存在非空 `hubbard` 列表。
- `[CTRL]`、`[SYS]`、`[OUT]` 不是全局必需：ARES 有默认值，检查不把省略字段当成错误。
- `control.calculation` 省略按 ARES 默认 `scf`；其余已定义字段不凭空补写。

## 4. k 点

- `mode` 必须存在；`gamma` 只允许 `mode`。
- `automatic`：`grid` 必填，三个正整数；`shift` 若存在，三项均为 0 或 1。
- `spacing`：`spacing` 必填、有限正数；`shift` 规则同上。
- `reduced`：`generators` 必填，三行三列有限数矩阵且非奇异；`shift` 若存在，三项有限数。
- `explicit`：`points` 必填、非空；每项四元数组，前三项有限数，权重有限正数，权重和
  必须在 `1e-9` 容差内等于 1。
- `line`：`npoints` 必填且为正整数；`path` 必填、至少两个节点；节点为三个有限数，
  或“字符串标签 + 三个有限数”四项数组。
- 已识别的 `kpoints` 字段超出当前 mode 允许集合时报错。未知字段仍按第 2 节警告。

## 5. 类型、范围与生成器一致性

检查以下工具层可判定的规则；不检查 ARES 的完整科学适用范围：

- 控制：`control.max_seconds` 正整数；`structure`/`pseudo_dir`/`outdir`/`prefix` 若存在为
  字符串。
- 物种：`starting_magnetization`、`angle1_deg`、`angle2_deg` 有限数；
  `d2_c6_ha_bohr6`/`d2_vdw_radius_bohr` 若存在为有限正数。
- 系统：`ecutwfc`/`ecutrho`/`degauss`/`tot_charge`/`tot_magnetization` 有限数，
  `ecutwfc`/`ecutrho`/`degauss` 非负；`nspin` 只能为 1/2/4；`nbnd` 非负整数；
  `nr1`/`nr2`/`nr3` 正整数。
- 电子：`electron_maxstep` 正整数；`conv_thr` 有限正数；`mixing_beta` 为 -1 或
  `(0, 1]` 有限数；`diago_thr_init` 有限非负数；`diago_david_ndim`/`mixing_ndim`
  正整数；`extra_bands` 非负整数。
- 离子/晶胞：`ions.nstep` 非负整数；`ions.etot_conv_thr`/`ions.force_conv_thr` 有限正数；
  `cell.cell_conv_thr` 有限正数；`cell.press` 有限数。
- optics/output：`omega_max` 有限正数；`npoints` 整数且 ≥ 2；`broadening` 有限正数；
  旧 `omega_max_ev`/`broadening_ev` 报 `invalid_input`；
  `dos_delta_e_ev` 有限正数；`dos_emin_ev`/`dos_emax_ev` 有限数，二者同时存在时
  `dos_emax_ev > dos_emin_ev`。
- Hubbard：`u` 有限非负数；`j` 有限非负数且 `j <= u`；条目必须有 `species` 或
  `atoms`（恰好一个目标选择）、有 `orbital` 或 `shells`；无 `shells` 时 `orbital` 和 `u`
  必填。`shells` 内部字段不展开检查。
- 自旋一致性：`lspinorb = true` 需要 `nspin = 4`；`noncolin = true` 不能配 `nspin = 2`；
  非零 `starting_magnetization` 需要 `nspin = 2/4`；非零 `angle1_deg`/`angle2_deg`
  需要 `nspin = 4`。
- XC：`scan`/`r2scan` 需要 `xc_backend = libxc`。
- 固定势任务检查：`bands`/`nscf` 的 `kpoints` 必须存在且 mode 为 `line` 或 `explicit`
  （工具生成策略）；`optics` 不得显式 `output.save_eigen = true`。
- `md` 目标报告 `code = "unsupported_task"` 警告，不改变退出码。

## 6. 问题码

| code | 默认级别 | 含义 |
| --- | --- | --- |
| `invalid_input` | error | TOML/词表/读取层输入错误 |
| `missing_section` | error | 必需 section 缺失 |
| `missing_key` | error | 必需 key 缺失 |
| `empty` | error | 必需值为空 |
| `invalid_type` | error | 类型不符合 |
| `out_of_range` | error | 数值或形状超范围 |
| `duplicate_label` | error | 物种标签重复 |
| `inconsistent` | error | 生成器/字段组合不一致 |
| `unknown_field` | warning | 当前词表不认识但保留的字段 |
| `unsupported_task` | warning | 当前 ARES 不支持的任务（`md`） |

## 7. 边界

- 不读取 `STRUCT` 指向的结构文件，不验证结构与 `SPEC` 标签是否对应；不检查伪势文件、
  UPF 类型、截断能是否足够、FFT 网格是否收敛、源电子态匹配、求解器能力或实际运行。
- 不运行 ARES，不复制 ARES 的完整输入校验；未知字段不导致失败。
- T11 的检查规则可随 T12/T13 等后续任务扩展，但已发布问题码和 JSON 顶层结构保持稳定。

## 8. 验收与测试矩阵

| 编号 | 验收项 | 证据要求 |
| --- | --- | --- |
| CFC-A1 | 输入与词表 | 语法/词表错误转报告；unknown 字段警告；不修改文件 |
| CFC-A2 | 必需项 | 缺失/空物种、label/pseudo、重复 label、kpoints mode、DFTU enable |
| CFC-A3 | k 点 | 四种模式的必需字段、类型、范围、权重和路径形状 |
| CFC-A4 | 数值/一致性 | 类型和范围、自旋一致性、meta-GGA libxc、bands/nscf kpoints、optics SAVEEIG、md 警告 |
| CFC-A5 | CLI/JSON | 默认文件、文本/`--json`、退出码 0/3/5、稳定字段和只读 |
| CFC-A6 | 质量门 | 完整测试、ruff、文档链接 |

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 设计、检查规则、JSON/退出码契约、测试计划 | 设计冻结（已完成） |
| R1 | `check_config`、CLI、文本/JSON 输出和测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约文档同步、完整检查、验收记录 | 全部验收行有证据，工作树干净（已完成） |
