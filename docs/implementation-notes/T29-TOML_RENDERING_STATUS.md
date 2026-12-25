# T29-TOML_RENDERING 状态

- 状态：已完成（R1）
- 任务：`T29-TOML_RENDERING`

## 实现结果

- `core/toml_render.py`：新增可读 TOML 渲染器；包含子数组的列表按项换行，内层数组保持
  单行，标量数组保持单行。
- `ares/config.py`：配置生成使用新渲染器；`config init` 和 `nscf` 派生输出共用字段注释
  渲染；补入 `[OPT]` 和派生基础字段注释。
- `ares/kpoints.py`：`kpoints generate` 片段使用新渲染器，`KGEN`、`KPOINTS`、`KWKPATH`
  双层数组均为多行。
- 测试：新增多行数组、光学注释和基础字段注释测试；全量 `801 passed`。

## 验证

- 目标测试：`tests/test_kpoints_cli.py`、`tests/test_nscf_input.py`、
  `tests/test_config_init.py` 相关用例通过。
- 全量测试：801 passed。
- `ruff check .` / `ruff format --check .`：通过；195 files already formatted。
