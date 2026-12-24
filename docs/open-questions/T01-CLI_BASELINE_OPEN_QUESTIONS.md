# T01-CLI_BASELINE 开放问题

- 任务：`T01-CLI_BASELINE`
- 阶段：R0 决策完成，进入 R1
- 结论：以下问题均已决定，当前没有阻塞 R1 的开放问题。

## T01-OQ-01 `--version` 的精确输出格式（decided）

- 决定：采用单行格式
  `arestools <version> (ARES report schema <schema>)`。
- 理由：便于脚本解析和人工确认；版本号取自 `ares_tools.__version__`，报告 schema 取自
  `core.schemas.ARES_REPORT_SCHEMA`。
- 影响：`cli/main.py`、版本测试和用户脚本。

## T01-OQ-02 最小菜单的实现范围（decided）

- 决定：T01 直接实现最小交互菜单，而不是占位返回错误。
  - 菜单项：`1 help`（等价 `arestools --help`）、`2 version`（等价
    `arestools --version`）、`0 exit`。
  - 执行菜单项前打印等价命令行，并调用同一个 `main(argv)`。
  - 执行 help/version 后返回菜单；`0`/`q`/`quit` 或 EOF 退出 0；非法输入写 stderr 并继续。
  - 菜单只通过 TTY 入口进入，非 TTY 的 `--menu` 返回 2 且不读取 stdin。
- 理由：满足最小可用交互体验，同时保持“菜单只是命令行前端”，后续任务在菜单表中增量
  增加业务命令。
- 影响：`cli/menu.py`、`cli/main.py`、测试和后续菜单扩展。

## T01-OQ-03 未分类 `AresToolsError` 的退出码（decided）

- 决定：增加 `EXIT_INTERNAL = 1`；`AresToolsError.exit_code = 1`，具体子类使用 2–6。
  同步更新设计 4.4 和软件架构 10 节，明确它表示未分类内部项目错误，正常输入不应触发。
- 理由：给项目异常基类一个明确兜底，避免未分类项目错误被误映射为输入/产物错误；真正的
  未预期 Python 异常仍继续抛出。
- 影响：`core/errors.py`、CLI 错误映射、设计退出码表。

## T01-OQ-04 CLI 帮助、错误和 hint 的语言（decided）

- 决定：CLI 帮助、错误、`Hint:`、菜单文本使用**英文**；项目文档继续使用中文。
- 理由：
  - 中文文本在非 UTF-8 输出环境（部分 Windows 控制台/重定向管道、`PYTHONIOENCODING=ascii`
    等）可能触发编码错误，英文默认更兼容。
  - CLI 面向 PyPI/跨平台用户，英文帮助和错误是成熟 Python 项目的常见做法；机器可读契约
    仍是退出码和结构化输出，帮助文本不作为稳定解析接口。
  - 文档和设计保持中文，不影响项目内部协作。
- 影响：CLI 字符串、测试断言和后续子命令的 help/error 文本；若以后需要本地化，可在
  单独任务中引入，不改变退出码和输出结构。

## 已确定的边界（不作为开放项）

- 无参数且非 TTY：不读取 stdin，帮助在 stdout、诊断在 stderr，返回 2。
- `--menu` 且非 TTY：返回 2，不读取 stdin。
- 有子命令时严格非交互；本任务不实现具体子命令。
- 子命令注册入口：`_register_subcommands(subparsers)`；公共选项辅助：
  `add_run_location_options(parser)`。
