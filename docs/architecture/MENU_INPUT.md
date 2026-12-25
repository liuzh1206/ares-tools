# arestools 菜单类输入设计草案

- 状态：历史草案；菜单输入已由 T20 实现，当前模块划分见
  [SOURCE_ARCHITECTURE](SOURCE_ARCHITECTURE.md)，菜单树见
  [T20_INTERACTIVE_MENU](T20_INTERACTIVE_MENU.md)
- 范围：在现有 TTY 最小菜单上增加菜单导航和交互式参数输入
- 非目标：不把业务逻辑搬进菜单，不改变有子命令时的非交互行为，不提供全局/用户级
  默认配置，不运行 ARES

## 1. 当前实现与缺口

现有 `cli/menu.py` 只有：

1. help（等价 `arestools --help`）
2. version（等价 `arestools --version`）
3. exit

它已经满足 T01 的最小菜单契约，但没有业务命令导航，也没有逐项参数输入。新增功能应保持
“菜单只组装等价 CLI argv，再调用同一个 `main(argv)`”的边界。

## 2. 交互模型

- 入口：无参数且 stdin/stdout 都是 TTY；非 TTY 的行为保持 T01 不变。
- 第一版使用纯数字/文字选择，不引入 readline、curses、颜色或方向键依赖。
- 每个菜单显示标题、可选条目、`0 exit`、`b back`（子菜单）。
- 提示类型：
  - 必填路径/文本；
  - 带默认值的可选输入，直接回车使用默认；
  - 枚举选择，显示合法值；
  - 可重复输入（例如 `--species`、`--hubbard`），空行结束；
  - 是/否确认（破坏性操作必须确认）；
  - `b` 返回上一级，`q`/`0`/EOF 退出。
- 每个叶子执行前打印等价命令行；菜单不打印或修改业务输出。
- 命令返回非零时，显示结果并回到菜单；菜单自身正常退出仍返回 0。
- 菜单项和参数只构造 CLI argv。文件读取、结构解析、词表映射、配置合并等仍由
  `ares/config.py` 等业务模块完成。

## 3. 推荐的第一版范围

优先做参数最多、命令行最容易出错的配置和 k 点输入：

```text
arestools menu
  1. Configuration
       1. init
       2. derive
       3. check
       4. apply
       0. back
  2. K points
       1. generate
       0. back
  3. Inspect
       1. inspect
       0. back
  4. Results
       1. bands extract
       2. dos extract
       0. back
  5. Plotting
       1. bands plot
       2. dos plot
       0. back
  0. exit
```

- `config init`/`derive`/`apply` 和 `kpoints generate` 提供完整向导。
- `config check`、`inspect` 提供简化向导（路径和主要开关）。
- 结果提取/绘图第一版只提供主要参数，不追求所有组合都可在菜单里完成。
- Wannier 暂不提供菜单项；PAO 由 T24 的独立菜单入口提供；T07/T08 的光学命令仍按当前范围暂缓。
- 后续如果确认需要，再补全所有参数或完整编号菜单；不在第一版一次性覆盖全部
  参数组合。

## 4. 菜单结构设计

每个叶子对应一个已存在的 CLI 命令和参数描述。菜单树只负责：

- 显示分组和条目；
- 读取用户输入；
- 校验空值/局部合法性（必要时把错误留给 CLI）；
- 组装 `argv`；
- 打印预览并调用 `execute(argv)`。

菜单树的具体模型和模块划分见第 8 节：`MenuGroup`、`CommandSpec` 和 `PromptSpec`。
`PromptSpec.option` 必须与 argparse 一致；不从菜单单独发明新的参数名或业务校验。
业务校验、词表校验和文件安全由目标命令执行。这样测试可以断言“菜单输入 → 等价 argv”，
不需要测试两套业务逻辑。

## 5. 与 CLI 和非交互模式的关系

- 有子命令时仍严格非交互，不读取 stdin；菜单不会成为默认参数来源。
- 缺少必需参数时，非菜单命令不弹交互补全；用户应使用菜单或显式参数。
- 菜单不读取 `HOME` 下的偏好文件，也不写菜单历史；没有全局默认配置。
- 菜单中的配置文件位置仍由用户输入或 CLI 默认决定，默认行为沿用 T09/T10/T12 设计。

## 6. 安全与边界

- 菜单本身不写 ARES 配置；只有调用 `config init/derive/apply` 等业务命令时才产生写入。
- `config apply` 的替换操作在菜单中必须显式确认，dry-run 与替换模式分开。
- 文件覆盖仍受各业务命令的 `--force`/`--replace` 规则约束；菜单不绕过。
- 菜单执行失败不修改目标文件；返回菜单后可继续操作。
- 菜单不调用 ARES；ASE 和 matplotlib 是基础依赖，由对应命令自身加载，菜单不预判依赖缺失。

## 7. 测试与验收草案

- 菜单输出和选择：编号、非法输入、`b`、`q`/`0`、EOF。
- TTY/非 TTY：无参数行为不变；非 TTY 不等待输入。
- 每个叶子只调用注入的 `execute`；断言 argv 与手工命令等价。
- 可重复参数、空行结束、默认值、枚举选择、破坏性确认。
- 命令失败后返回菜单，不吞掉或伪造退出码。
- 菜单不直接调用 `ares.config`/`ares.kpoints` 业务函数。
- 不增加依赖，不改变现有 CLI 的 stdout/stderr 和退出码契约。

## 8. 整体架构与扩展点

目标是让菜单**引擎稳定、菜单内容数据化**：以后新增业务命令时，只需在命令目录中追加条目，
不改菜单导航、输入循环和退出逻辑。

### 8.1 三层结构

```text
cli/main.py            参数解析、业务分派、退出码
        ▲
        │ execute(argv)
cli/menu.py            菜单引擎：菜单遍历、提示、预览、导航
        │
        ▼
cli/menu_catalog.py    数据目录：MenuGroup/CommandSpec/PromptSpec 和当前菜单树
```

- `cli/menu.py`：只负责菜单 UI 和交互状态，不包含任何业务命令名、参数语义、文件处理或
  `ares.config`/`ares.kpoints` 调用。
- `cli/menu_catalog.py`：只定义菜单数据模型和当前菜单树；不导入业务模块，不执行 I/O。
- `cli/main.py`：仍然是唯一执行入口。菜单叶子只调用 `execute(argv)`，最终进入同一个
  argparse 分派和业务层。

依赖方向固定为 `main -> menu -> menu_catalog`；`menu_catalog` 只依赖标准库和自身数据模型，
避免菜单与业务模块或解析器形成循环依赖。

### 8.2 数据模型草案

```python
@dataclass(frozen=True)
class PromptSpec:
    option: str
    label: str
    kind: Literal["text", "path", "choice", "integer", "float", "bool", "repeat"]
    required: bool = False
    default: str | None = None
    choices: tuple[str, ...] = ()
    help: str | None = None


@dataclass(frozen=True)
class CommandSpec:
    id: str
    label: str
    argv: tuple[str, ...]
    prompts: tuple[PromptSpec, ...] = ()
    confirm: bool = False


@dataclass(frozen=True)
class MenuGroup:
    id: str
    title: str
    entries: tuple[MenuGroup | CommandSpec, ...]
```

- `MenuGroup` 可以嵌套，形成任意层级的分组；`CommandSpec` 是最小执行叶子。
- `argv` 保存目标命令前缀（如 `("config", "init")`），`PromptSpec.option` 保存该命令实际
  使用的 CLI 选项（如 `"--task"`、`"--structure"`）。
- 菜单引擎根据 `kind` 读取输入，把非空值按 `option` 顺序追加到 `argv`，再由 `execute` 执行。
- 重复输入类字段空行结束；布尔/确认类字段接受 `y`/`n`、`yes`/`no` 和空行默认。
- `confirm=True` 的条目在预览后额外要求确认；不把确认逻辑写进业务模块。

### 8.3 新增功能时怎么加

1. 先完成对应 CLI 命令和业务实现。
2. 在 `menu_catalog.py` 的合适分组追加一个 `CommandSpec`；只有需要逐项询问的参数才写
   `PromptSpec`，其余参数由用户在执行后的命令行中补充或后续扩展。
3. 新分组作为 `MenuGroup` 加入根菜单；已有分组内追加条目不需要改 `menu.py`。
4. 如果现有 `kind` 不能表达某种输入，才在菜单引擎增加一种 `PromptSpec.kind` 类型；仍只
   负责构造 argv，不调用业务函数。

这样未来新增 `inspect`、绘图参数、k 点自动路径选项等，只需扩充菜单目录，不需要重新设计
导航引擎。当前未实现的光学命令/Wannier 不预先放入目录，避免出现不可执行的菜单项。

### 8.4 一致性与校验

- 所有 `CommandSpec.id`、`MenuGroup.id` 在整棵树中唯一；`argv` 前缀必须能从当前 CLI
  parser 执行；`PromptSpec.option` 必须是目标命令声明的选项。
- 菜单目录是 UI 的单一入口；不要在其他模块再维护一份命令列表。
- 菜单条目的显示顺序即目录顺序，不动态按当前目录内容增删条目。
- 命令是否可用完全由命令自身决定；ASE 和 matplotlib 是基础依赖，菜单不预判依赖缺失。
- 测试可以展开目录并验证每个叶子的 `argv` 和选项，确保新增条目不会悄悄与 CLI 偏离。

## 9. 待确认

1. 第一版是否按第 3 节的“配置/k 点完整向导 + 其他命令简化向导”范围实现？
2. 是否要求所有命令都在菜单中提供完整参数输入，还是允许部分命令只提供常用参数？
3. 菜单失败后是否只显示结果并返回菜单，还是允许用户直接返回 shell？
4. 菜单是否需要提供“显示等价命令后确认再执行”，还是直接执行命令？

范围确认后再分配正式任务编号，并按任务协议补 R0 三件套；本文件不改变当前已实现的 CLI
行为，也不作为 `T12-CONFIG_APPLY` 的 R1 实现。
