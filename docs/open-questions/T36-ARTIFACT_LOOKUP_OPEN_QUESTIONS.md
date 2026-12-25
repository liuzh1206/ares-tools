# T36-ARTIFACT_LOOKUP 待确认项

- 状态：已关闭
- 依据：总体设计 OQ-08、[7.1.1 数据后处理产物定位](../architecture/ARES_TOOLS_DESIGN.md)

## 已决定

- 输入配置 outdir/prefix 优先；报告存在时优先报告 artifacts，报告缺失或未声明时使用规范
  文件名。
- 只给 outdir 搜索时，多个不同 prefix 明确报错并列出候选。
- `--file` 是最后的显式兜底，仍按 kind/schema/格式校验。
- `inspect` 仍以报告为中心，不采用扫描模式。

无未决问题。投影能带和光学后处理在实现时也必须复用同一 resolver。
