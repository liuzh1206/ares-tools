# T01-CLI_BASELINE 实施状态

- 任务分支：`feat/t01-cli-baseline`
- 基线分支/提交：`main` @ `ac015e2`
- 需求依据：[T01 设计](../architecture/T01_CLI_BASELINE.md)、
  [总体设计](../architecture/ARES_TOOLS_DESIGN.md)第 4 节、
  [任务拆分](../architecture/TASKS.md)的 `T01-CLI_BASELINE`
- 当前阶段：R0（设计方案待确认）
- 第一个未完成阶段：R1（实现）

## 范围

- 实现 `core/errors.py` 的项目异常层级和退出码映射。
- 实现 `cli/main.py` 的根 parser、子命令注册接口、统一分派、`--version`、`--menu`、
  无参数/TTY 行为、公共运行选项辅助。
- 实现 `cli/menu.py` 的 T01 菜单边界占位。
- 增加 `core/schemas.py` 的 ARES 报告 schema 常量。
- 增加单元和子进程集成测试；验证 `arestools` 与 `python -m ares_tools` 行为一致。

## 不做

- 任何业务子命令（`inspect`、`bands`、`dos`、`optics`、`kpoints`、`config`）。
- 完整 VASPKIT 风格编号菜单。
- ARES 配置、结构、报告或数据文件解析。
- 修改设计中的既有退出码 2–6 语义；新增退出码建议见开放问题。

## 依赖

- 无前置任务。后续子命令任务依赖本任务提供的 parser/分派和公共选项。

## 阶段表

| 阶段 | 交付 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计文档、三件套、待确认问题 | 任务分支 | 设计问题向用户列出并记录 | 进行中（待确认） |
| R1 | 错误体系、CLI 骨架、版本/TTY 边界、单元测试 | R0 确认 | 目标测试通过，任务文档更新 | 未开始 |
| R2 | 设计/架构同步、完整检查、入口与打包验证 | R1 | 全部验收行有证据，工作树干净 | 未开始 |

## 已确定约定

- 根 parser 的 `prog` 固定为 `arestools`，`python -m ares_tools` 复用同一 parser。
- 无参数非 TTY：帮助写 stdout，诊断写 stderr，退出码 2，不读取 stdin。
- `--menu` 非 TTY：项目用法错误，退出码 2，不读取 stdin。
- 子命令注册通过 `_register_subcommands(subparsers)`，handler 由
  `parser.set_defaults(handler=...)` 提供。
- 运行类公共选项由 `add_run_location_options(parser)` 提供；`--config` 默认值为 `None`，
  由后续命令解析为 `<dir>/ares.toml`。
- 未预期异常不被吞掉；只有 `AresToolsError` 被 CLI 映射为退出码。

## 已知限制

- T01 不注册实际子命令。
- T01 不实现完整交互菜单；菜单占位返回行为待确认。
- 版本输出格式、基类兜底退出码和 CLI 文本语言待用户确认后冻结到设计文档。

## 下一步恢复动作

读取本文件、[T01 设计](../architecture/T01_CLI_BASELINE.md)和开放问题；确认待决项后进入 R1，
先实现错误体系和 parser/分派，再补测试和 TTY/version 行为。
