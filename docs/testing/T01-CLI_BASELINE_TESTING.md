# T01-CLI_BASELINE 测试矩阵

- 任务：`T01-CLI_BASELINE`
- 分支：`feat/t01-cli-baseline`
- 当前阶段：R1（实现中，测试待执行）

## 验收映射

| Gate/test ID | 用例/输入 | 参考/期望 | 容差或限制 | 命令/产物 | 状态 |
| --- | --- | --- | --- | --- | --- |
| T01-A1 版本输出 | `main(["--version"])`、`python -m ares_tools --version` | `arestools <version> (ARES report schema 1)`；stdout 一行；stderr 空；返回 0 | 精确字符串 | `pytest tests/test_cli.py`；子进程集成 | Pending |
| T01-A2 帮助输出 | `main(["--help"])` | 返回 0；stdout 含 usage、`--version`、`--menu`；stderr 空 | 关键字匹配 | `pytest tests/test_cli.py` | Pending |
| T01-A3 无参数非 TTY | fake 非 TTY stdin/stdout，无参数调用 | 不读取 stdin；返回 2；帮助在 stdout；诊断在 stderr | 不阻塞（测试应在秒级结束） | `pytest tests/test_cli.py` | Pending |
| T01-A4 `--menu` 非 TTY | fake 非 TTY stdin/stdout，`--menu` | 不读取 stdin；返回 2；stderr 含终端/子命令提示 | — | `pytest tests/test_cli.py` | Pending |
| T01-A5 TTY 菜单边界 | fake TTY + 替换 `menu.run` | 无参数和 `--menu` 都调用同一个菜单入口 | 菜单入口由 `main` 传入 | `pytest tests/test_cli.py` | Pending |
| T01-A6 argparse 用法错误 | 未知选项、未知子命令 | 返回 2；stderr 含 usage；不抛出 `SystemExit` 给调用方 | — | `pytest tests/test_cli.py` | Pending |
| T01-A7 错误到退出码 | dummy handler 抛出基类及五个具体子类 | 返回 1/2/3/4/5/6；stderr 含 message 和 hint；stdout 为空 | 仅在测试内注册 dummy command | `pytest tests/test_cli.py` | Pending |
| T01-A8 未预期异常 | dummy handler 抛出普通异常 | 异常继续抛出，不返回成功 | — | `pytest tests/test_cli.py` | Pending |
| T01-A9 公共选项 | `add_run_location_options` 的默认值和显式参数 | `--dir=.`；`--config` 默认 `None`；`--prefix`/`--outdir` 可覆盖 | — | `pytest tests/test_cli.py` | Pending |
| T01-A10 模块入口 | `python -m ares_tools --version`；无参数 DEVNULL | 版本输出与 `main` 一致；无参数返回 2 且不阻塞 | 子进程超时保护 | `pytest tests/test_cli_entry.py` | Pending |
| T01-A11 错误类 | 各异常类型实例化 | 退出码 1/2/3/4/5/6 与设计/任务决定一致；`Hint:` 格式化正确 | — | `pytest tests/test_errors.py` | Pending |
| T01-A12 可选依赖导入 | 在不安装 `seekpath` 的环境导入 CLI | 导入成功，不依赖 `seekpath`/`spglib` | 当前开发环境无 `seekpath` | `pytest tests/test_package.py`；导入检查 | Pending |
| T01-A13 质量门 | 全量检查 | `python -m pytest`、`ruff check .`、`ruff format --check .` 通过 | — | 命令输出 | Pending |
| T01-A14 最小菜单交互 | fake TTY + 替换 input，输入 help/version/非法项/退出或 EOF | 打印等价命令行并调用同一个 `main(argv)`；非法输入写 stderr；退出返回 0 | 不读取非 TTY stdin | `pytest tests/test_cli.py` | Pending |

## 基线失败

- R0 阶段生产代码尚未修改；CLI 入口当前仍抛出 `NotImplementedError`，属于已知基线状态。

## 未测试/暂缓

- 完整业务编号菜单：阶段 2；T01 只实现 help/version/exit 最小菜单。
- 实际子命令业务：由后续任务测试。
- 无真实 ARES 运行、无网络请求。
