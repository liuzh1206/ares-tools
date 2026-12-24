# T12-CONFIG_APPLY 设计

- 状态：已完成（R2）
- 任务：`T12-CONFIG_APPLY`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 5.5/6.3 节、[软件架构](SOFTWARE_ARCHITECTURE.md)第 6.3 节、
  [任务拆分](TASKS.md)
- 范围：`config apply` 将 TOML 片段合并进已有 ARES TOML 配置
- 非目标：不重新生成整份默认配置，不提供全局/用户级默认配置文件，不解析科学字段含义，
  不调用 ARES；不处理 Wannier/PAO 专属片段
- 现有契约：配置文件为 ARES TOML；默认文件名、默认路径和默认配置生成方式沿用 T09/T10
  及现有 CLI 设计，本命令只处理显式指定的目标文件和片段文件

## 1. CLI

```text
arestools config apply --target TARGET --fragment FRAGMENT
                       [--replace] [--dry-run]
```

- `--target` 和 `--fragment` 都必须显式给出，不查找全局默认配置，不自动生成默认配置。
- `--replace` 才允许替换目标中已存在的同名简单顶层 section。
- `--dry-run` 只计算并显示将发生的变化，不备份、不写入、不修改目标。
- 片段或目标不可读/不可写：I/O 错误，stderr，退出码 5。
- TOML、词表或合并规则错误：stderr，退出码 3。
- 用法错误：退出码 2。
- 成功或仅提示 warning：退出码 0。

成功时的 stdout：

- 有变化：`applied: <abs-target>`、`backup: <abs-backup>`。
- 无变化：`no changes: <abs-target>`，不创建备份。
- `--dry-run`：输出从原文到新文的 unified diff；没有变化时为空。warning 写 stderr。

## 2. 片段格式

- 片段是 UTF-8 TOML，使用现有 `config.load` 读取和词表规范化。
- 只接受一个或多个**简单的顶层 table section**，例如 `[CTRL]`、`[SYS]`、`[KPTS]`、
  `[OPT]`、`[OUT]`；不接受根标量、嵌套 table（如 `[ADV.DFTU]`）、数组 table
  （`[[SPEC]]`）、inline table（`a = { ... }`）或 section 内的嵌套 table。
- 已知数组 table 作用域（如 `SPEC`）即使写成单个 `[SPEC]` table 也拒绝；不得把数组
  table 改写成普通 table。
- 片段至少包含一个 section，不能是空文件或只有注释。
- 已知 section/key 的名字使用 ARES 大写名称，枚举写数字，布尔写 `true`/`false`；输入接受
  大写或规范小写名称、枚举词或数字、`true`/`false`/`1`/`0`。
- 已知 section 内的未知字段原样保留并输出 warning；未知的简单顶层 section 保持其原始
  名称并输出 warning，无词表映射时不改名。
- 片段自身的注释不要求保留；目标文件中未触及的文本必须保留。

## 3. section 身份与文本合并

1. 用 `config.load` 校验目标文件和片段；目标可以包含嵌套 table、数组 table、注释和未知
   section，这些内容不在本命令的修改范围内。
2. section 身份按词表规范化后的顶层名称判断：`[KPTS]` 与 `[kpoints]` 是同一 section。
   未知名称按原名称比较。
3. 片段 section 在目标中不存在：追加到目标末尾；存在且未给 `--replace`：报错，不写文件；
   存在且给 `--replace`：替换该 section。
4. 只替换目标中对应**简单顶层 section** 的 header 和正文；目标中的嵌套 table、数组 table、
   未知 section 和其他 section 保持原文。替换 `[CTRL]` 不应删除独立的 `[CTRL.STATS]`。
5. section 边界由原文文本定位，不从完整反序列化结果重写目标。紧邻下一 section 的尾部空行
   和注释保留；目标开头、各未触及 section、文件末尾的原文保持原样。
6. 追加时保留目标末尾既有文本，并只在需要时补换行；新 section 使用大写名称、数字枚举和
   `true`/`false`。
7. 无法可靠定位 section 边界、无法保证合并后 TOML 有效，或片段含第 2 节排除的结构时，
   直接失败且不修改目标文件。
8. 合并后的文本必须重新通过 TOML/词表解析校验，才能进入备份和写出阶段。

## 4. 目标与片段校验边界

- 目标文件只要求是合法 TOML、符合当前词表，不要求它是完整可运行配置；因此本命令不调用
  需要完整配置的 `config check` 检查规则。
- 片段使用同一词表转换；不解析科学参数，不判断赝势、源态、DFT+U 或运行能力。
- 片段/目标的未知字段不导致失败，按 warning 报告；未触及的未知 section/字段不删除。
- 不读取结构、赝势、报告或 ARES 程序。

## 5. 备份、临时文件和原子替换

- 有实际变化时，修改前将目标原字节备份到同目录：
  - 首个备份为 `<target>.bak`；
  - 已存在则依次尝试 `<target>.bak.1`、`<target>.bak.2`、…；
  - 使用独占创建，绝不覆盖已有备份。
- 备份成功后才写目标；先写同目录临时文件、关闭/刷写，再原子替换目标。
- 备份、临时写入或替换失败时返回 I/O 错误，目标文件不得被部分写入；已成功创建的备份可以
  保留。
- 无实际变化时不备份、不写文件。
- `--dry-run` 不创建备份，也不修改目标。

## 6. 接口与实现位置

- `ares/config.py`：`apply_fragment`/`ApplyResult`，片段解析、section 定位/合并、
  dry-run diff 和错误语义。
- `core/fs.py`：不覆盖已有备份的备份创建、原子替换。
- `cli/main.py`：`config apply` 参数、stdout/stderr 和退出码。
- 不新增依赖；使用标准库文本处理和现有 TOML/词表读取。

## 7. 验收与测试矩阵

| 编号 | 验收项 | 证据要求 |
| --- | --- | --- |
| CFA-A1 | 片段读取/转换 | 大小写名称、数字枚举、布尔、已知/未知字段；拒绝嵌套/数组/inline/根标量 |
| CFA-A2 | section 身份/合并 | `[KPTS]`/`[kpoints]` 同节；默认只追加；`--replace` 替换；嵌套/未知 section 保留 |
| CFA-A3 | 文本保真 | 注释、未知 section、原始顺序、未触及文本逐字保留；边界行/末尾换行正确 |
| CFA-A4 | 安全写入 | `.bak`/编号备份、不覆盖备份、dry-run 不写、失败不破坏目标、原子替换 |
| CFA-A5 | CLI/错误 | 成功/无变化/dry-run 输出；退出码 2/3/5；目标/片段不可读；重复 section 需 `--replace` |
| CFA-A6 | 质量门 | 完整测试、ruff、文档链接 |

## 8. 决定

1. `--target` 和 `--fragment` 必须显式给出；本命令不引入全局默认配置文件，也不自动生成
   默认配置。配置格式、默认位置和默认生成方式继续按现有 T09/T10 设计处理。
2. `--replace` 仅针对同名简单顶层 section；嵌套 table、数组 table 和 inline table 不在
   第一版合并范围。
3. 目标已有的复杂 section 和未知 section 原样保留，不在本命令中展开或重写。
4. 未知 fragment 名称保留原名并 warning；已知名称按词表统一输出。
5. 无变化时不备份；有变化时备份后才写；dry-run 不写。

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 设计、片段/合并/备份/输出契约、测试计划 | 设计冻结（已完成） |
| R1 | `apply_fragment`、备份、CLI、文本保真与测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约文档同步、完整检查、验收记录 | 全部验收行有证据，工作树干净（已完成） |
