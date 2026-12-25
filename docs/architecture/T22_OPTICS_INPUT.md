# T22-OPTICS_INPUT 设计

- 状态：已完成（R2）
- 任务：`T22-OPTICS_INPUT`
- 依据：[任务拆分](TASKS.md)、[T10-CONFIG_DERIVE](T10_CONFIG_DERIVE.md)、
  [ARES 输入规范](../../../ARES2026/docs/guides/INPUT_REFERENCE.md)（外部基线）
- 范围：`nscf --task optics` 的直接光学输入参数、菜单输入和 fragment 兼容
- 非目标：光学结果提取/绘图（T07/T08 仍跳过）、重算介电函数、把 optics 加入 `config init`；
  本任务是 ARES 原生 `[OPT]` optics，不是 PAO 性质计算（后者在 T24）

## 1. 目标

optics 是独立固定势任务（`CALC=11`），必须从匹配的 SCF 配置派生，不是在 SCF/NSCF
上增加布尔开关。当前 `--optics-file` 已经可用；本任务补上直接输入：

```text
arestools nscf --from SCF --task optics \
  --optics-omega-max 1.102479665270 \
  --optics-npoints 600 \
  --optics-broadening 0.004997907816 \
  -o optics.toml
```

## 2. 输入契约

- ARES 当前 `[optics]` 字段为 `omega_max`、`npoints`、`broadening`，单位和展宽使用 Hartree；
  旧 `omega_max_ev`/`broadening_ev` 不再接受。
- 词表更新为当前 ARES 名称：`omega_max`、`npoints`、`broadening`；对应大写别名
  `OMEGAMAX`、`NEDOS`、`CSHIFT`。生成 TOML 继续输出大写名称。
- 直接参数：
  - `--optics-omega-max`：有限正数，单位 Ha。
  - `--optics-npoints`：整数且 ≥ 2。
  - `--optics-broadening`：有限正数，单位 Ha。
- 直接参数只在 `--task optics` 时允许；给其他目标任务时拒绝。
- 直接参数与 `--optics-file` 互斥；同时给出时拒绝。
- 没有直接参数、没有 fragment 时保持已有行为：复制源 `[OPT]`，不猜测新值。
- 直接参数覆盖源 `[OPT]` 中对应字段；未给出的字段保留源值或 ARES 默认。直接参数通过对象
  合并，不拼接文本。
- 生成的光学输入使用字段注释渲染；`[OPT]` 字段写明单位或含义。

## 3. CLI 与菜单

- `nscf --task optics` 提供 `--optics-omega-max`、`--optics-npoints`、`--optics-broadening`。
- 菜单 NSCF / PAO input generation 在 Calculation 为 optics 时提供直接参数和 fragment 两种
  输入；direct 是默认方式，fragment 是补充入口（复用现有文件输入）。
- 菜单最终打印等价命令行并调用同一个 CLI；生成前确认、预检 warning 和字段/摘要状态颜色
  沿用 T20 规则。
- 非 optics 目标不接受光学输入项。

## 4. 校验与测试

- `config.check` 对 `omega_max` 要求有限正数、`npoints` 至少 2、`broadening` 有限正数。
- 旧 eV 字段在校验/读取中明确失败，不静默转换。
- 测试：词表大小写/别名、直接参数生成、源段合并、fragment 替换、互斥和非 optics 拒绝、
  范围和单位校验、菜单等价 argv。

## 5. 不做

- 不实现 `optics extract`、`optics plot` 或解析 `.optics.dat`。
- 不改变 optics 的固定势来源要求，不把 optics 加入自包含任务生成。
