# T04-INSPECT 设计

- 状态：已完成（R2）
- 任务：`T04-INSPECT`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 7 节、[软件架构](SOFTWARE_ARCHITECTURE.md)第 7 节、
  [源码架构](SOURCE_ARCHITECTURE.md)、[任务拆分](TASKS.md)
- 范围：`src/ares_tools/ares/artifacts.py`、`src/ares_tools/ares/config.py` 的最小读取层、
  `inspect` 子命令、对应测试和 `tests/fixtures/ares_runs/`
- 非目标：解析 `.eigen.dat`/`.bands.dat`/`.dos.dat`/`.pdos.dat`/`.optics.dat` 科学数据、
  读取 `.log` 获取科学信息、扫描目录补产物、实现 `T09-CONFIG_INIT` 及之后的完整配置功能

## 1. 目标

实现最小但完整的运行检查入口：

- 解析 `inspect` 的运行上下文：目录、输入配置、prefix、outdir、报告路径。
- 读取 ARES 报告 `<outdir>/<prefix>.json` schema 1，校验必需字段。
- 只按报告 `artifacts` 列表发现产物，映射内部 kind 并检查存在性，不扫描目录。
- 输出文本摘要和稳定的 `--json` schema 1，不使用 `.log` 作为科学数据源。
- 为后续 `extract` 提供可复用的 `RunContext`/`Artifact` 数据模型和配置读取层。

## 2. 数据模型

### 2.1 `Artifact`

冻结 dataclass：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `kind` | 字符串枚举 | `report`、`log`、`steps`、`eigen`、`bands`、`bands_projection`、`dos`、`pdos`、`optics`、`other` |
| `path` | `pathlib.Path` | 解析后的绝对路径 |
| `exists` | `bool` | 检查时文件或目录是否存在 |

### 2.2 `RunContext`

冻结 dataclass，字段为：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `directory` | `Path` | 解析后的计算目录绝对路径 |
| `config` | `Path` | 解析后的输入配置绝对路径 |
| `report` | `Path` | 解析后的报告绝对路径 |
| `prefix` | `str` | 配置或显式覆盖的 prefix |
| `outdir` | `Path` | 解析后的 outdir 绝对路径 |
| `calculation` | `str` | 报告中的实际 calculation |
| `status` | `str` | 报告中的 status |
| `converged` | `bool \| None` | 报告 `summary.converged`，运行中可为 `None` |
| `artifacts` | `tuple[Artifact, ...]` | 报告声明的产物，保持报告顺序 |
| `nkpoints` | `int \| None` | 报告 `system.basis.kpoints` |
| `nbands` | `int \| None` | 报告 `system.bands` |
| `nspin` | `int \| None` | 报告 `system.electronic.nspin` |

计数只从报告的可选 `system` 对象读取；报告没有该对象或字段时保持 `None`，不从配置推算 k
点数或其他科学计数。

## 3. 运行上下文

### 3.1 路径解析

1. `--dir` 为计算目录，默认当前目录；解析为绝对路径写入 `RunContext.directory`。
2. `--config` 为输入配置；未提供时为 `<dir>/ares.toml`。显式相对路径按当前工作目录解析，
   不按 `--dir` 或配置目录解析。
3. 通过 `ares.config.load` 读取输入 TOML，并使用 `ares.vocabulary.normalize_document`
   规范化名称、枚举和布尔值。
4. `prefix` 取配置 `[CTRL]` 的 `prefix`（规范小写名称），默认 `ares`；`--prefix` 显式覆盖。
   `prefix` 必须是非空 TOML 字符串。
5. `outdir` 取配置 `[CTRL]` 的 `outdir`，默认 `./`；`--outdir` 显式覆盖。相对 outdir 按输入
   配置所在目录解析；`--outdir` 的相对写法使用同一基准。`outdir` 必须是非空 TOML 字符串。
6. 报告路径为 `<outdir>/<prefix>.json`，解析为绝对路径。
7. 配置中的 `calculation` 仍被读取和规范化，但 `inspect` 输出的是报告中的实际 calculation。
   显式 ARES 子命令可能覆盖配置里的 calculation，因此两者不一致不视为报告错误。

所有路径字段（`directory`、`config`、`report`、`outdir`、产物路径）对外输出解析后的绝对路径。

### 3.2 配置读取层

`ares/config.py` 在 T04 只增加最小 `load(path)`：

- 以 UTF-8 读取 TOML，调用 `vocabulary.normalize_document`；
- 文件不存在、权限或其他 I/O 失败使用 `FileIOError`（退出码 5）；
- 无效 UTF-8、无效 TOML 或词表/名称/枚举错误使用 `InputError`（退出码 3）；
- 不实现 `init`、`derive`、`apply`、`check`；这些由后续任务补齐。

## 4. 报告解析

报告必须是 JSON object，必需字段：

| 字段 | 校验 |
| --- | --- |
| `schema` | 整数且等于 1；其他值明确报不支持 |
| `calculation` | 非空字符串 |
| `status` | `running`、`completed`、`failed`、`stopped` 之一 |
| `summary` | JSON object，且包含 `converged` |
| `summary.converged` | `true`、`false` 或 `null` |
| `artifacts` | 字符串数组；每项非空 |

`system` 是可选对象，只用于可选的 `nkpoints`/`nbands`/`nspin` 展示。其他未知字段忽略。
报告缺必需字段、字段类型不符、JSON 无效、schema 不支持都使用 `ArtifactError`（退出码 4）。
报告文件不存在也使用 `ArtifactError`（退出码 4）；读取权限/底层 I/O 失败使用 `FileIOError`
（退出码 5）。

不读取 `.log` 来确定状态、收敛性、calculation 或产物。

## 5. 产物发现

序号、内容和顺序完全以报告 `artifacts` 为准：

- 相对路径按输入配置所在目录解析；绝对路径保持原样并规范化为绝对形式。
- 报告主文件（解析后的 `report` 路径）映射为 `report`。
- 其他路径按文件名后缀映射：`.log` → `log`，`.steps` → `steps`，`.eigen.dat` → `eigen`，
  `.bands.proj.dat` → `bands_projection`，`.bands.dat` → `bands`，`.dos.dat` → `dos`，
  `.pdos.dat` → `pdos`，`.optics.dat` → `optics`；其余（包括目录和其他 JSON）为 `other`。
- `exists` 使用 `Path.exists()`，目录也按存在处理。
- 报告列出的产物缺失时保留条目并输出 `exists: false`，`inspect` 不失败；不根据配置推断
  文件名，也不扫描目录补充产物。
- 报告未列出报告自身时，不额外添加 `report` 产物；`RunContext.report` 仍保存报告路径。

## 6. CLI 与输出

子命令：

```text
arestools inspect --dir RUN [--config FILE] [--prefix P] [--outdir DIR] [--json]
```

命令只解析参数、调用 `artifacts.inspect_run` 并输出版本化结果。文本输出包含：

- `directory`、`config`、`report`、`prefix`、`outdir`；
- `calculation`、`status`、`converged`；
- `nkpoints`、`nbands`、`nspin`（不可用时显示 `unavailable`）；
- 产物列表，每项显示 kind、存在状态和绝对路径。

`--json` 输出 schema 1，字段顺序固定为：

```json
{
  "schema": 1,
  "directory": "/abs/run",
  "config": "/abs/run/ares.toml",
  "report": "/abs/run/work/ares.json",
  "calculation": "bands",
  "status": "completed",
  "converged": true,
  "prefix": "ares",
  "outdir": "/abs/run/work",
  "nkpoints": 40,
  "nbands": 12,
  "nspin": 1,
  "artifacts": [
    {"kind": "bands", "path": "/abs/run/work/ares.bands.dat", "exists": true}
  ]
}
```

类型契约：

- `schema` 为整数；`converged` 为布尔或 `null`；计数为整数或 `null`；
- 路径字段为绝对路径字符串；
- `artifacts` 为对象数组，保持报告顺序；`exists` 为布尔；
- 成功时 stdout 只包含 JSON，诊断/错误只写 stderr。

实现接口：

- `ares.config.load(path) -> dict[str, Any]`：读取并规范化输入 TOML；
- `ares.artifacts.inspect_run(directory=".", *, config=None, prefix=None, outdir=None) -> RunContext`：
  解析运行上下文、报告、产物和计数；
- `ares.artifacts.inspect_payload(context) -> dict[str, object]`：生成稳定 `--json` schema 1
  文档。

## 7. 错误与退出码

| 情况 | 异常 | 退出码 |
| --- | --- | --- |
| 参数用法、空路径参数等 CLI 语义错误 | `UsageError` | 2 |
| 配置 TOML/词表/字段内容错误 | `InputError` | 3 |
| 配置或报告底层读取失败、权限错误 | `FileIOError` | 5 |
| 报告缺失、JSON 无效、schema 不支持、必需字段缺失 | `ArtifactError` | 4 |

报告解析失败不退回 `.log`。报告列出的产物缺失不是 `inspect` 的失败条件。

## 8. 测试与夹具

- 真实夹具目录：`tests/fixtures/ares_runs/scf_si_gamma/`。
- 夹具来自一次真实的 ARES 小算例输出：2 原子 Si、Gamma、LDA、8 带、SCF 收敛；输入和
  输出文件随夹具保存。机器相关的绝对路径前缀在夹具中改为相对路径，数值和结构字段不变。
- 夹具包含 `ares.toml`、`ares.json`、`ares.eigen.dat` 和 `ares.steps`；不提交 `.log`、
  WFC 清单或二进制密度/波函数，报告仍声明这些产物以覆盖缺失状态行为。
- 测试同时使用临时构造的边界报告验证 schema、错误和产物映射；真实夹具作为格式和验收证据。
- 覆盖：默认/覆盖 prefix/outdir、配置读取和大小写、报告必需字段/状态/收敛区分、产物
  kind/缺失状态/不扫描目录、`.log` 误导内容不参与、文本/JSON stdout 纯净、非 TTY 和退出码。

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T04 三件套、设计和入口文档同步 | 已完成 |
| R1 | `config.load`、`inspect_run`、CLI、真实夹具和测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 合同同步、完整检查、验收记录 | 全部验收行有证据，工作树干净（已完成） |

## 10. 已决定事项

- 路径对外一律输出解析后的绝对路径，避免相对路径基准歧义。
- `--config` 的显式相对路径按当前工作目录；配置/覆盖的 outdir 和报告相对产物按输入配置
  所在目录。
- 报告必需字段和 `summary.converged` 按第 4 节校验；报告中的可选 `system` 计数缺失时为
  `null`。
- inspect 对报告列出的缺失产物输出 `exists: false`；需要读取该产物的命令才以退出码 4 失败。
- 配置读取统一放在 `ares.config.load`，T09 在 T04 的最小读取层上扩展。
