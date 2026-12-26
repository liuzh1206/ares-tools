# T40-FRAMEWORK_REFRESH 设计

- 状态：已完成
- 任务：`T40-FRAMEWORK_REFRESH`
- 范围：菜单表述和文档一致性；EPC 输入路径与默认值；拆分 `cli/main.py` 和
  `cli/menu.py`；最终功能审计
- 非目标：增加新计算；改变现有 CLI 语义；用重构夹带功能变化；修改 T39 的 PAO 图型

## 1. 菜单表述

保持现有层级关系（`NSCF` 内包含 PAO 输入、PAO 结果在 DOS 下面、EPC 结果在
`Other results`），只修正标签：

- `NSCF input generation` → `NSCF / PAO input generation`
- `NSCF/bands/DOS/PDOS/optics input` → `Fixed-potential input (NSCF/bands/DOS/PDOS/optics)`
- `PAO result extraction / plotting` → `PAO results extraction / plotting`
- `EPC input generation` → `ARES-EPC input generation`
- `Other results` → `ARES-EPC results`
- 表单字段 `Source ARES input` → `Source ARES TOML (structFile)`
- 不再保留 `PAO input generation` 子菜单；三个 PAO 输入动作直接展开到 NSCF 菜单

菜单节点名称、帮助文字、README/USAGE 和任务状态文档必须同步。顶层编号不再因为本次
文案调整而改变；后续把 EPC 结果处理移到结果组（第 10 项），EPC input 移到输入生成组
（第 3 项），Help/Version 保持最后。

## 2. EPC 输入

以 ARES-EPC 规范为准：

- `calcType` 默认值为 `phonon`，不再使用本包的 `elph` 默认值。
- `structFile` 写相对输出文件所在目录的路径；ARES-EPC 按进程工作目录解析，运行时从输出目录
  启动或保持相对路径有效。
- 保留 ARES TOML 源校验和现有核心参数约束。
- 89 个注册键与 ARES-EPC `inputKeys.h` 的来源记录在测试中核对；不复制逐键科学
  校验逻辑。
- `--set` 仍是原始键值透传，未知键拒绝；验证边界在文档中明确。

## 3. CLI 拆分

纯重构，行为不变：

- `cli/main.py`：`main`、错误退出码映射、交互入口和测试兼容导出。
- `cli/parser.py`：argparse 构建和子命令注册。
- `cli/commands/`：按领域拆分 handler，共享的选项/输出辅助放独立模块。
- `cli/main.py` 保留现有测试依赖的 `_register_subcommands`、`_is_interactive`、
  `_PAO_PROPERTY_VALUE_KEYS`、`add_run_location_options` 等符号。

## 4. 菜单拆分

纯重构，行为不变，建议转成 `cli/menu/` 包：

- `menu/__init__.py`：`run`、顶层菜单和测试兼容导出。
- `menu/engine.py`：屏幕、表单引擎、导航、执行、颜色/错误渲染。
- `menu/drafts.py`：表单状态对象和选项规格。
- `menu/actions.py`：动作实现（必要时再按领域拆）。
- `menu/tree.py`：菜单树定义。

测试通过既有路径导入的私有符号继续可访问；重构 commit 不改变测试断言。

## 5. 功能审计

完成 PAO/EPC/菜单/拆分后，对照 README、USAGE、TASKS、T37/T38、`--help` 和菜单树
检查遗漏。已知候选：

- EPC `EPC_PLOT_KINDS` 只有 4 类，其余仍仅 extract；
- PAO `cond_*`/`linresp.*` 未进入 kind 注册表；
- T37 R4 中尚未实现的 EPC/PAO 后期绘图。

审计只报告缺口和后续任务，不在审计阶段顺便改未批准的功能。

## 6. 审计结果

审计记录见 [T40 功能审计](../implementation-notes/T40-FRAMEWORK_REFRESH_AUDIT.md)。
PAO 的 23 个注册结果类型和 `cond`/`linresp` 输入配置驱动入口已覆盖；EPC 14 个类型
全部可绘图；菜单里的 `Column`/`Temperature`/`Mu`/`Spin`/`Label` 字段已提供。
