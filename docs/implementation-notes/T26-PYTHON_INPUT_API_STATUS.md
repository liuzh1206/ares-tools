# T26-PYTHON_INPUT_API 状态

- 任务：`T26-PYTHON_INPUT_API`
- 分支：`dev`（用户要求不新建分支）
- 基线：`4a81abc docs: move version history to README end`
- 当前阶段：已完成（R1）
- 首个未完成阶段：无

## 范围

新增可写的 `AresInput`：可从现有模板/文件构造，按 ARES 词表修改任意参数，自动创建缺失的
中间块，追加表数组条目，按 ARES 规则写出并检查；同时补开发者文档入口和 Python API 指南。

## 排除

- 不运行 ARES、不做完整科学校验。
- 不新增 CLI 子命令；现有 builder/CLI 行为不变。
- 不自动修改 ARES 默认值或猜科学参数。
- 不自动为表数组补空条目。

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 |
| --- | --- | --- | --- |
| R0 | 设计、路径/数组/未知字段/检查边界、测试矩阵、开放问题 | 基线 | 文档冻结并提交 |
| R1 | `AresInput`、`build_pao_config`、`check_config_document`、`render_toml`、测试、开发者文档 | R0 | 目标测试与全量检查通过 |

## 实现结果

- `ares/input.py`：新增 `AresInput`，支持 `from_document`/`load`/`from_init`/`from_derived`/
  `from_pao_properties`、`get`/`set`/`append`/`remove`、规范模型与 ARES 形式的转换、
  `render`/`write` 和本地 `validate`；非法路径、未知名称和越界数组有明确错误。
- `ares/config.py`：新增 `build_pao_config`、`check_config_document` 和 `render_toml`；
  `generate_pao_config`/`check_config` 的既有行为保持。
- `src/ares_tools/__init__.py`：顶层导出 `AresInput` 和 `build_pao_config`。
- 文档：新增 `docs/guides/PYTHON_API.md`；README 增加开发者文档入口、Python 脚本示例和
  Python API 链接；PyPI 说明与使用指南同步；`DEVELOPMENT.md`、源码架构和设计文档记录新模块。
- 测试：新增 `tests/test_python_input.py`（12 项）；`tests/test_package.py` 同步公开导出和
  模块列表。
