# T04-INSPECT 测试矩阵

- 当前阶段：R1
- 设计：[T04-INSPECT 设计](../architecture/T04_INSPECT.md)
- 状态：[T04-INSPECT 状态](../implementation-notes/T04-INSPECT_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| T04-A1 | 运行上下文 | 默认配置、`--dir`、`--config`、`--prefix`、`--outdir` 解析正确；outdir 相对配置目录 | 待实现 | 待验证 |
| T04-A2 | 配置读取 | 输入配置接受大写/规范小写名称；无效 TOML/词表错误为退出码 3，I/O 错误为 5 | 待实现 | 待验证 |
| T04-A3 | 报告解析 | schema 1；必需字段、status、converged 类型校验；区分 status 与 converged | 待实现 | 待验证 |
| T04-A4 | 产物发现 | 只使用报告 artifacts；相对路径基准正确；kind 映射正确；检查 exists；不扫描目录 | 待实现 | 待验证 |
| T04-A5 | 真实夹具 | 真实 ARES 小算例上定位报告和 `.eigen.dat`，并正确显示缺失的声明产物 | 待生成 | 待验证 |
| T04-A6 | `.log` 独立性 | 存在误导性 `.log` 时，inspect 的 calculation/status/converged/产物仍来自配置与报告 | 待实现 | 待验证 |
| T04-A7 | 输出 | 文本摘要与稳定 `--json` schema 1；字段类型、顺序和绝对路径正确 | 待实现 | 待验证 |
| T04-A8 | 错误退出码 | 缺报告/schema 不支持/字段不全为 4；配置内容错误为 3；I/O 错误为 5；参数错误为 2 | 待实现 | 待验证 |
| T04-A9 | CLI 边界 | 非 TTY 不等待输入；`--json` stdout 纯净；诊断写 stderr | 待实现 | 待验证 |
| T04-A10 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | 待执行 | 待验证 |

## 夹具计划

- 目标目录：`tests/fixtures/ares_runs/scf_si_gamma/`。
- 真实 ARES 小算例：2 原子 Si、Gamma、LDA、8 带、SCF 收敛、开启 stress。
- 保留 `ares.toml`、`ares.json`、`ares.eigen.dat`、`ares.steps`。
- 不提交 `.log`、WFC 清单、二进制密度/波函数或其他大文件；报告的 `artifacts` 仍声明这些
  路径，以验证缺失产物显示。
- 夹具报告中的机器相关绝对路径改为相对路径；数值、结构、状态和产物列表顺序保持不变。
- 输入/输出文件来源、提取命令和校验和在 R1 完成后写入本节和夹具说明。

## 执行证据

R0 阶段尚无实现测试；R1/R2 完成后在此记录目标测试、完整检查和夹具校验和。
