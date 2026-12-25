# T20-INTERACTIVE_MENU 开放问题

- 当前阶段：已完成（R2）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)

## 已解决

| 编号 | 问题 | 用户决定 |
| --- | --- | --- |
| MENU-Q1 | 刷新方式 | 不做全屏 TUI；只刷新固定摘要区域 |
| MENU-Q2 | 设置保存 | 菜单会话内保留草稿，退出不持久化 |
| MENU-Q3 | k 点输入 | 菜单直接收集模式与参数，不要求先生成片段 |
| MENU-Q4 | 菜单范围 | 一级菜单以 SCF/relax input generation 为首项、NSCF input generation 为第二项，覆盖运行检查、Bands、DOS/PDOS、配置检查/应用、PAO、Help、Version |
| MENU-Q5 | 输入简写 | 选择项支持数字和唯一前缀，所有枚举（含泛函/XC backend）使用编号；必填未设置字段红色、已设置绿色，默认不染色，摘要同步 |
| MENU-Q6 | 执行后行为 | 业务命令成功后退出；失败/取消留在菜单；Help/Version 返回菜单 |
| MENU-Q7 | 输入校验/覆盖 | 每个输入确认都校验格式和范围；提示/错误在固定区域覆盖，重新设置清除旧模式参数 |
| MENU-Q8 | 上下文显示 | `Current settings` 块在 SCF/relax input generation 的子菜单和提示上方持续显示；其他功能显示动作上下文 |
| MENU-Q9 | 生成命令确认 | SCF/relax、NSCF、PAO 生成前确认并显示 `--dry-run` 预检 warning；有 warning 默认 `[y/N]`，无 warning 默认 `[Y/n]`；warning 不阻断，取消返回表单 |
| MENU-Q10 | 字段/摘要状态色 | 必填未设置红色、用户设置后绿色、默认不染色；用户把默认字段改成显式值后也绿色；重开表单保留会话内设置状态 |
| MENU-Q11 | 片段入口 | 片段是补充入口；k 点、optics 等都能直接生成，不要求先准备片段文件 |

## 开放

当前无开放问题。独立 `kpoints generate` 命令保留为 CLI 高级入口，不在本次菜单一级入口中。
