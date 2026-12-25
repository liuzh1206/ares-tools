# T30-CONFIG_INIT_OUTPUT 状态

- 状态：已完成（R1）
- 任务：`T30-CONFIG_INIT_OUTPUT`

## 实现结果

- `cli/main.py`：`config init` 的 `-o` 默认改为空，省略时按任务生成
  `<task>.toml`；显式 `-o` 行为不变。
- `cli/menu.py`：`ConfigInitDraft` 增加任务对应的默认输出，`Output path` 摘要、编辑默认值
  和等价命令行使用 `<task>.toml`。
- README、USAGE、Python API 示例统一使用 `scf.toml`；`config check` 示例改为
  `scf.toml`。
- 测试：SCF/relax/vc-relax/md 默认输出和菜单默认输出通过；全量 `804 passed`。

## 验证

- 目标测试：`tests/test_config_init_cli.py`、`tests/test_cli.py` 相关用例通过。
- 全量测试：804 passed。
- `ruff check .` / `ruff format --check .`：通过；199 files already formatted。
