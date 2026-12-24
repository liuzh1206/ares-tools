# T04-INSPECT 开放问题

- 任务：`T04-INSPECT`
- 设计：[T04-INSPECT 设计](../architecture/T04_INSPECT.md)
- 当前阶段：已完成（R2）
- 阻塞项：无；下列问题均已在 R0 决定，不阻塞 R1。

## OQ-1 配置读取放在哪里

- 问题：T04 需要读取输入配置，但完整配置模块属于 T09。
- 备选：在 `artifacts.py` 中临时读取；或在 `ares/config.py` 中提供最小 `load`。
- 决定：在 `ares/config.py` 提供最小 `load`，T04 只使用读取层，T09 再扩展。
- 影响：`ares/config.py`、`ares/artifacts.py`、T04 依赖和 T09 配置模型。

## OQ-2 JSON/文本路径格式

- 问题：设计示例使用相对路径，真实报告的产物路径可能是绝对路径。
- 备选：保持输入字面路径；相对计算目录显示；统一解析为绝对路径。
- 决定：所有对外路径字段统一使用解析后的绝对路径。
- 理由：避免相对路径基准和符号链接歧义，并与 ARES 报告常用绝对路径一致。
- 影响：`inspect` 输出、`RunContext`、后续 extract 命令和设计 7.2 示例。

## OQ-3 报告列出的产物缺失时是否失败

- 问题：报告声明了产物但文件不存在，`inspect` 应该失败还是显示缺失状态。
- 备选：失败退出 4；保留条目并显示 `exists: false`。
- 决定：`inspect` 保留条目并输出 `exists: false`，不失败；需要读取该产物的命令使用退出码 4。
- 影响：`Artifact`、`inspect` 输出、架构 7.2 产物规则。

## OQ-4 报告必需字段

- 问题：schema 1 报告包含多个已知字段，inspect 需要校验哪些。
- 决定：必需 `schema`、`calculation`、`status`、`summary`（含 `converged`）、`artifacts`；
  `system`、`input`、采样等为可选字段，未知字段忽略。
- 影响：报告解析、错误消息和测试负例。

## OQ-5 `--config` 与 outdir 的相对基准

- 问题：显式配置路径、配置中的 outdir 和 `--outdir` 应以哪个目录为基准。
- 决定：显式 `--config` 相对路径按当前工作目录；配置/覆盖的 outdir 按输入配置所在目录；
  报告中的相对产物路径也按输入配置所在目录。
- 影响：运行上下文解析、报告和产物路径。

## OQ-6 科学计数的来源

- 问题：k 点数、带数和自旋数从哪里读取。
- 决定：只从报告可选 `system` 读取（`basis.kpoints`、`bands`、`electronic.nspin`）；缺失时
  输出 `null`。`inspect` 不从配置推算 k 网格。
- 影响：`RunContext` 可选计数、JSON schema 和文本摘要。

## OQ-7 错误层级

- 问题：配置缺失/格式错误和报告缺失/格式错误分别使用哪个退出码。
- 决定：配置底层 I/O 失败为 5，配置内容错误为 3；报告缺失、JSON 无效、schema 不支持或
  必需字段缺失为 4；参数语义错误为 2。
- 影响：`config.load`、报告解析、CLI 错误和测试。

## OQ-8 真实验收夹具的提交边界

- 问题：真实验收需要保留多少 ARES 输出。
- 决定：提交输入配置、报告、`.eigen.dat` 和 `.steps`；不提交 `.log`、WFC 清单或二进制
  密度/波函数。报告中的机器相关路径改为相对路径，数值和字段不变。
- 影响：`tests/fixtures/ares_runs/scf_si_gamma/`、任务测试记录和缺失产物测试。
