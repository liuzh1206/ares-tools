# T28-NSCF_KPOINT_RULES 状态

- 状态：已完成（R1）
- 任务：`T28-NSCF_KPOINT_RULES`
- ARES 基线：`ARES2026@d9745854e`（2026-12-25）

## 实现结果

- `config.build_derived_config`：`nscf` 仍要求设置 k 点，但接受全部模式；模式限制只保留给
  `bands`。
- `config.check`：任务 k 点规则同步，`nscf` 不再因 gamma/automatic 等模式报错；其他任务
  的 `line` 模式只给 warning。
- `cli/main.py` 和 `cli/menu.py`：更新帮助/菜单提示，去掉 `nscf` 的 line/explicit 限制。
- `build_derived_config`：`dos`/`pdos`/`optics` 的 `line` 模式生成 warning，不拒绝。
- 测试：新增 `nscf --kpoints gamma`、菜单 gamma、模式规则和 line warning 测试；全量
  `799 passed`。

## 验证

- 目标测试：`tests/test_config_derive.py`、`tests/test_nscf_input.py`、
  `tests/test_config_check.py`、`tests/test_cli.py` 相关用例通过。
- 全量测试：799 passed。
- `ruff check .` / `ruff format --check .`：通过；190 files already formatted。
