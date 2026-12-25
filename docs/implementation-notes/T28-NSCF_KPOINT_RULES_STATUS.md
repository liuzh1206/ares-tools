# T28-NSCF_KPOINT_RULES 状态

- 状态：进行中（R0）
- 任务：`T28-NSCF_KPOINT_RULES`
- ARES 基线：`ARES2026@d9745854e`（2026-12-25）

## 当前结果

- 已定位到三处 nscf/bands 共用限制：
  - `config.build_derived_config` 的 k 点模式检查；
  - `config.check` 的任务一致性检查；
  - NSCF 菜单的提交前检查。
- 尚未修改生产代码。

## 计划

1. 将模式限制只保留给 `bands`，`nscf` 允许全部模式。
2. 为 `dos`/`pdos`/`optics` 的 `line` 模式增加生成 warning。
3. 更新 CLI help、菜单提示和任务文档。
4. 增加 `nscf --kpoints gamma` 和自动网格测试。
