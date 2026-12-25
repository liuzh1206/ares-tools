# T28-NSCF_KPOINT_RULES 设计

- 状态：已完成（R1）
- 任务：`T28-NSCF_KPOINT_RULES`
- 依据：[NSCF 输入设计](T25_NSCF_INPUT.md)、[配置派生](T10_CONFIG_DERIVE.md)、
  ARES2026 `d9745854e` 的 k 点校验
- 依赖：`T25-NSCF_INPUT`

## 1. 背景

当前 `nscf` 生成器把 `nscf` 和 `bands` 都限制为 `line` 或 `explicit` k 点。ARES 接受
`nscf` 的全部 k 点模式；只有 `line` 模式本身对任务有要求，`line` 可用于 `bands`、`nscf`
或 PAO 能带路径。

## 2. 规则

- `bands`：仍要求 k 点输入，并限制为 `line` 或 `explicit`。
- `nscf`：仍要求设置 k 点，但允许 `gamma`、`automatic`、`spacing`、`reduced`、
  `explicit`、`line` 全部模式。
- `dos`、`pdos`、`optics`：k 点可选，允许全部模式；未提供时沿用 SCF 源 k 点。
- 对 `dos`、`pdos`、`optics` 使用 `line` 模式时只给 warning，不拒绝生成，因为 ARES
  会把 `line` 限制在 `bands`/`nscf`/PAO 能带路径。
- 不改变 `config init` 的 k 点规则，也不改变其他任务生成行为。

## 3. 验收

- `nscf --task nscf --kpoints gamma` 可直接生成。
- `bands` 非 `line`/`explicit` 仍报错，缺少 k 点仍报错。
- `dos`/`pdos`/`optics` 的任意模式不报错；`line` 给出 warning。
- `config check` 的任务 k 点规则与生成器一致。
- 全量测试和 Ruff 检查通过。
