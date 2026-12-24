# T01-CLI_BASELINE 实施状态

- 任务分支：`feat/t01-cli-baseline`
- 基线分支/提交：`main` @ `ac015e2`
- 需求依据：[T01 设计](../architecture/T01_CLI_BASELINE.md)、
  [总体设计](../architecture/ARES_TOOLS_DESIGN.md)第 4 节、
  [任务拆分](../architecture/TASKS.md)的 `T01-CLI_BASELINE`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无

## 范围

- 实现 `core/errors.py` 的项目异常层级和退出码映射。
- 实现 `cli/main.py` 的根 parser、子命令注册接口、统一分派、`--version`、`--menu`、
  无参数/TTY 行为、公共运行选项辅助。
- 实现 `cli/menu.py` 的最小交互菜单（help/version/exit）。
- 增加 `core/schemas.py` 的 ARES 报告 schema 常量。
- 增加单元和子进程集成测试；验证 `arestools` 与 `python -m ares_tools` 行为一致。

## 不做

- 任何业务子命令（`inspect`、`bands`、`dos`、`optics`、`kpoints`、`config`）。
- 完整 VASPKIT 风格编号菜单。
- ARES 配置、结构、报告或数据文件解析。
- 修改设计中的既有退出码 2–6 语义；已按决策加入退出码 1。

## 依赖

- 无前置任务。后续子命令任务依赖本任务提供的 parser/分派和公共选项。

## 阶段表

| 阶段 | 交付 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计文档、三件套、待确认问题 | 任务分支 | 设计问题向用户列出并记录 | 已完成 |
| R1 | 错误体系、CLI 骨架、版本/最小菜单/TTY 边界、单元测试 | R0 确认 | 目标测试通过，任务文档更新 | 已完成 |
| R2 | 设计/架构同步、完整检查、入口与打包验证 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 结果

- R1 提交：`0abe6e9 feat(cli): implement T01 CLI baseline`。
- 验收矩阵全部 Passed；`pytest` 34 passed，`ruff check`/`format --check` 通过。
- `python -m build` 生成 sdist/wheel，`twine check` 均 PASSED；`arestools --version`、
  `python -m ares_tools --version`、非 TTY 无参数和伪终端最小菜单已手工验证。
- 本轮不发布新版本；里程碑发布仍按路线图在 M1 完成时进行。

## 已确定约定

- 根 parser 的 `prog` 固定为 `arestools`，`python -m ares_tools` 复用同一 parser。
- 无参数非 TTY：帮助写 stdout，诊断写 stderr，退出码 2，不读取 stdin。
- `--menu` 非 TTY：项目用法错误，退出码 2，不读取 stdin。
- 子命令注册通过 `_register_subcommands(subparsers)`，handler 由
  `parser.set_defaults(handler=...)` 提供。
- 运行类公共选项由 `add_run_location_options(parser)` 提供；`--config` 默认值为 `None`，
  由后续命令解析为 `<dir>/ares.toml`。
- 未预期异常不被吞掉；只有 `AresToolsError` 被 CLI 映射为退出码。
- `--version` 输出 `arestools <version> (ARES report schema <schema>)`。
- 退出码 1 作为未分类 `AresToolsError` 的兜底，2–6 为具体错误子类；设计 4.4 同步补充。
- TTY 无参数或 `--menu` 进入最小菜单（help/version/exit），菜单调用同一个 `main(argv)`。
- CLI 帮助/错误/菜单文本使用英文；项目文档保持中文。

## 已知限制

- T01 不注册实际子命令。
- 菜单只有 help/version/exit，业务菜单项由后续任务增加。
- 版本格式、基类兜底退出码和 CLI 语言已确认并写入设计/OQ 记录。

## 下一步恢复动作

任务已关闭，无需恢复；下一任务为 `T02-VOCABULARY`。
