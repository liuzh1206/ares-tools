# T20-INTERACTIVE_MENU 开放问题

- 当前阶段：已完成（R2）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)

## 已解决

| 编号 | 问题 | 用户决定 |
| --- | --- | --- |
| MENU-Q1 | 刷新方式 | 不做全屏 TUI；只刷新固定摘要区域 |
| MENU-Q2 | 设置保存 | 菜单会话内保留草稿，退出不持久化 |
| MENU-Q3 | k 点输入 | 菜单直接收集模式与参数，不要求先生成片段 |
| MENU-Q4 | 菜单范围 | 一级菜单以 Input file generation 为首项，覆盖运行检查、Bands、DOS/PDOS、配置工具、Help、Version |
| MENU-Q5 | 输入简写 | 选择项支持数字和唯一前缀；必填项设置前显示 `(required)`，设置后显示当前模式 |
| MENU-Q6 | 执行后行为 | 业务命令成功后退出；失败/取消留在菜单；Help/Version 返回菜单 |
| MENU-Q7 | 输入校验/覆盖 | 每个输入确认都校验格式和范围；提示/错误在固定区域覆盖，重新设置清除旧模式参数 |
| MENU-Q8 | 上下文显示 | `Current settings` 块在 Input file generation 的子菜单和提示上方持续显示；其他功能显示动作上下文 |

## 开放

当前无开放问题。独立 `kpoints generate` 命令保留为 CLI 高级入口，不在本次菜单一级入口中。
