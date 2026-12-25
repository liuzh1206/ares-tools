# T31-NOTE_SEVERITY 状态

- 状态：已完成（R1）
- 任务：`T31-NOTE_SEVERITY`

## 实现结果

- `ares/kpoints.py`：`ase_auto_path` 返回的断开段/PBC 说明改为 note。
- `cli/main.py`：自动路径说明以 `arestools: note:` 输出；`config init`、`nscf` 和
  `kpoints generate` 使用新增 note 输出。
- `cli/menu.py`：预检收集 note，显示 `*** NOTE`，不生成 warning HINT，不改变确认默认值；
  note 在确认前展示且不会在实际执行后重复。
- 测试：自动路径 note、仅 note 时 `[Y/n]` 和 warning 默认值保持；全量 `805 passed`。

## 验证

- 目标测试：`tests/test_kpoints_auto_cli.py`、`tests/test_cli.py` 相关用例通过。
- 全量测试：805 passed。
- `ruff check .` / `ruff format --check .`：通过；203 files already formatted。
