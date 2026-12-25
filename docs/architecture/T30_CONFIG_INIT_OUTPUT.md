# T30-CONFIG_INIT_OUTPUT 设计

- 状态：已完成（R1）
- 任务：`T30-CONFIG_INIT_OUTPUT`
- 依据：[配置初始化](T09_CONFIG_INIT.md)、[输入派生](T10_CONFIG_DERIVE.md)
- 依赖：`T09-CONFIG_INIT`

## 1. 背景

`config init` 默认写 `ares.toml`，而 `nscf` 默认写 `<task>.toml`；用户文档又用
`nscf --from scf.toml` 衔接 SCF 输入。默认文件名和示例不一致，SCF 生成物很容易被
误认为必须叫 `ares.toml`。

## 2. 规则

- `config init` 省略 `-o/--output` 时写 `<task>.toml`：
  `scf.toml`、`relax.toml`、`vc-relax.toml` 或 `md.toml`。
- 菜单的 `Output path` 默认显示当前任务对应的文件名；任务改变且用户未显式改输出时，
  默认随任务变化。
- 显式 `-o/--output`、`-o -` 的拒绝行为和已有文件覆盖策略不变。
- `config check`、`inspect` 的默认文件仍按各自原设计，不在本次改动。

## 3. 验收

- `config init --task scf` 默认写 `scf.toml`，其他任务写对应任务名。
- 菜单默认输出和等价命令使用 `<task>.toml`。
- README、USAGE 和 Python 示例统一使用 `scf.toml`。
- 现有测试与新增默认输出测试通过。
