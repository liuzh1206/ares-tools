# T01-CLI_BASELINE 设计

- 状态：已完成（R2）
- 任务：`T01-CLI_BASELINE`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 4 节、[软件架构](SOFTWARE_ARCHITECTURE.md)、
  [源码架构](SOURCE_ARCHITECTURE.md)、[任务拆分](TASKS.md)
- 范围：`cli/`、`__main__.py`、`core/errors.py`、`core/schemas.py` 和对应测试
- 非目标：具体子命令的业务实现、完整交互菜单内容（后续任务扩展菜单项）、ARES 数据解析

## 1. 目标

完成可稳定演进的最小 CLI 骨架：

1. 建立项目异常层级和退出码映射。
2. 建立根 parser、子命令注册接口和统一分派入口。
3. 实现 `--version`、`--menu`、最小交互菜单、无参数/TTY 行为和公共运行选项约定。
4. 保证 `arestools` 与 `python -m ares_tools` 行为一致。
5. 用单元测试和子进程集成测试固定 stdout/stderr/退出码契约。

本任务不注册实际子命令；各子命令由后续任务通过同一注册入口加入。

## 2. CLI 结构

### 2.1 入口与根选项

```text
arestools [-h] [--version] [--menu] <command> ...
```

- `--version`：打印包版本和当前支持的 ARES 报告 schema。
- `--menu`：仅在交互式 TTY 中进入菜单。
- `-h/--help`：打印帮助并成功退出。
- 根 parser 使用 `prog="arestools"`，即使通过 `python -m ares_tools` 启动也保持相同的
  usage 文本。

### 2.2 入口流程

```text
main(argv):
  取 argv（None 时取 sys.argv[1:]）
  参数为空:
    是交互 TTY -> 菜单边界
    否则       -> 帮助写 stdout，诊断写 stderr，返回 2
  解析参数:
    argparse 的 help/version 正常退出 -> 保留其输出，转换退出码为 0
    argparse 用法错误                 -> 保留 argparse stderr，返回 2
  --menu:
    非 TTY -> 用法/交互错误，返回 2，不读取 stdin
    TTY    -> 菜单边界
  子命令:
    取得 handler -> 调用 handler(args)
    AresToolsError -> stderr 输出可操作消息，返回该错误的 exit_code
    未预期异常 -> 不伪装为成功，继续抛出
```

### 2.3 子命令注册与分派

- `build_parser()` 创建根 parser 和 `subparsers`，调用 `_register_subcommands(subparsers)`。
- `_register_subcommands` 是稳定的扩展点：后续任务在其内为子命令创建 parser，并通过
  `parser.set_defaults(handler=...)` 指定唯一的业务入口。
- 统一分派函数只检查 `handler`、调用它并返回整数退出码；不解析科学文件、不生成配置。
- 本任务不注册任何实际子命令；未知子命令由 argparse 报用法错误（退出码 2）。

### 2.4 公共运行选项

由 `add_run_location_options(parser)` 提供给后续运行类命令复用：

| 选项 | 默认值 | 含义 |
| --- | --- | --- |
| `--dir RUN` | `.` | 计算目录 |
| `--config FILE` | `None`，运行时解析为 `<dir>/ares.toml` | ARES 输入配置 |
| `--prefix P` | `None` | 覆盖配置中的 prefix |
| `--outdir DIR` | `None` | 覆盖配置中的 outdir |

本任务只提供选项构造辅助，不解析配置或访问文件。`--config` 不在 parser 默认值中绑定目录，
避免在后续命令解析前丢失“相对 TOML 目录”的语义。

## 3. 错误体系

### 3.1 类型

`core/errors.py` 定义：

| 类型 | 退出码 | 用途 |
| --- | --- | --- |
| `AresToolsError` | `1`（未分类内部错误） | 项目异常基类；承载 message/hint |
| `UsageError` | `2` | CLI 用法/交互边界错误 |
| `InputError` | `3` | 配置、结构、输入文件或参数内容错误 |
| `ArtifactError` | `4` | 缺失产物或产物格式/schema 不支持 |
| `FileIOError` | `5` | 写入冲突、权限、备份或 I/O 错误 |
| `OptionalDependencyError` | `6` | 可选依赖未安装（当前保留给未来可选依赖） |

### 3.2 消息

- 构造函数接受 `message` 和可选 `hint`；`hint` 表示可执行的下一步。
- 文本形式为 `message`；有 `hint` 时附加换行和 `Hint: ...`。
- CLI 在边界输出 `arestools: <文本>` 到 stderr，并返回对应退出码；stdout 不混入诊断。
- 错误对象不依赖 CLI；业务模块只抛出项目异常或由 CLI 明确处理的异常。

### 3.3 未预期异常

只有 `AresToolsError` 被 CLI 捕获并映射；其他异常继续抛出，由 Python 以非零状态结束，不
伪装为成功。`AresToolsError` 基类的兜底退出码为 `1`；正常输入不应触发基类。

## 4. 版本输出

确定格式（单行）：

```text
arestools <version> (ARES report schema <schema>)
```

`<version>` 取 `ares_tools.__version__`，`<schema>` 取 `core.schemas.ARES_REPORT_SCHEMA` 当前值 1。
`--version` 通过 argparse 的 version action 输出到 stdout 并以 0 退出；不写文件。

## 5. TTY 与菜单边界

- 交互判断要求 `sys.stdin.isatty()` 和 `sys.stdout.isatty()` 同时为真。
- 有子命令调用时严格非交互，不读取 stdin。
- 无参数且非 TTY：帮助输出到 stdout，诊断（含可用子命令提示）输出到 stderr，退出码 2；
  不等待 stdin。
- `--menu` 在非 TTY：以 `UsageError` 返回 2，提示在终端中使用子命令；不等待 stdin。
- 无参数且 TTY，或 `--menu` 且 TTY：进入 `cli.menu.run(execute=main)`。
- T01 的最小菜单：
  - 标题 `arestools menu`；
  - `1 help`（等价 `arestools --help`）、`2 version`（等价 `arestools --version`）、
    `0 exit`；
  - 执行菜单项前打印等价命令行，并通过同一个 `main(argv)` 执行；
  - 执行 help/version 后返回菜单；
  - `0`、`q`、`quit` 或 EOF 退出 0；
  - 非法输入写 stderr 并继续。
  - 菜单内容为英文；后续任务在菜单表中增加业务命令。

## 6. 测试设计

| 测试 | 目的 |
| --- | --- |
| 版本输出 | 精确断言 stdout 格式、版本号和报告 schema，stderr 为空，返回 0 |
| 帮助输出 | `--help` 返回 0，stdout 含 usage 和根选项 |
| 无参数非 TTY | 不读取 stdin，返回 2，帮助在 stdout，诊断在 stderr |
| `--menu` 非 TTY | 不读取 stdin，返回 2，stderr 有修复提示 |
| TTY 菜单边界 | 用 fake TTY + monkeypatch `menu.run` 验证无参数和 `--menu` 都走同一入口 |
| 最小菜单交互 | 输入 1/2/0；检查等价命令行、帮助、版本、退出；非法输入和 EOF 行为 |
| argparse 用法错误 | 未知选项/未知子命令返回 2，stderr 有 usage |
| 错误映射 | dummy handler 抛出各项目异常，返回对应 1–6 退出码，stderr 含 hint |
| 未预期异常 | dummy handler 抛出普通异常时不被吞掉或转成成功 |
| 公共选项 | `add_run_location_options` 的默认值和显式覆盖 |
| 模块入口 | `python -m ares_tools --version` 与 `main` 输出一致；非 TTY 无参数返回 2 |
| 错误类 | 各错误类型退出码和字符串格式 |

测试不依赖真实 ARES、不联网、不要求 TTY；使用 `capsys`、`monkeypatch` 和子进程 DEVNULL。

## 7. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T01 三件套、任务状态 | 用户确认待决问题后进入实现 |
| R1 | 错误体系、parser/分派、版本、最小菜单、TTY 边界、测试 | 目标测试通过，任务文档同步 |
| R2 | 契约文档同步、完整检查、打包入口验证 | 全部验收行有证据，工作树干净 |

## 8. 已确认决策

版本格式、最小菜单、基类退出码和 CLI 语言已确认，详见
[T01-CLI_BASELINE_OPEN_QUESTIONS.md](../open-questions/T01-CLI_BASELINE_OPEN_QUESTIONS.md)。
当前没有阻塞 R1 的开放问题。
