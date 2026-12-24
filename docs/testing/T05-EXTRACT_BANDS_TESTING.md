# T05-EXTRACT_BANDS 测试矩阵

- 当前阶段：R1
- 设计：[T05-EXTRACT_BANDS 设计](../architecture/T05_EXTRACT_BANDS.md)
- 状态：[T05-EXTRACT_BANDS 状态](../implementation-notes/T05-EXTRACT_BANDS_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| BND-A1 | 线路径配置兼容 | 配置读取接受 `[kpoints] path` 的标签/数值混合数组，其他 TOML 规则不变 | 待实现 | 待验证 |
| BND-A2 | Eigen 读取 | 真实标量 eigen、费米/计算元数据、数值权重/占据正确；保留 1-based 索引 | 待实现 | 待验证 |
| BND-A3 | Eigen 缺失值 | 真实 bands eigen 的 `unavailable` 权重/占据映射为缺失，必需数值不宽容 | 待实现 | 待验证 |
| BND-A4 | Bands 标量 | 真实 schema 1 bands、`# node`、`path_coordinate`、费米和隐式 spin 1 正确 | 待实现 | 待验证 |
| BND-A5 | Bands 自旋 | 真实 schema 2 bands 的 spin 1/2、费米和节点正确 | 待实现 | 待验证 |
| BND-A6 | 格式错误 | 不支持 schema、错列头、坏行、非有限必需值、缺必需字段明确失败且不部分输出 | 待实现 | 待验证 |
| BND-A7 | 筛选 | 自旋、带范围、能量窗口（Ha/eV）、组合筛选正确；无效筛选/空结果报错 | 待实现 | 待验证 |
| BND-A8 | Dataset/export | 列、单位、metadata、kind、schema、CSV/TSV/JSON 结构和原始精度正确 | 待实现 | 待验证 |
| BND-A9 | 输入选择/CLI | 默认 bands/eigen 优先级、`--file` 覆盖、`--format`/`-o`/`--force` 正确 | 待实现 | 待验证 |
| BND-A10 | 验证边界 | 非 TTY 不等待；stdout 无诊断；缺失/坏文件/参数/写冲突退出码正确 | 待实现 | 待验证 |
| BND-A11 | 输出安全 | 文件写入原子；不覆盖已有文件除非 `--force`；不覆盖源输入产物 | 待实现 | 待验证 |
| BND-A12 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | 待执行 | 待验证 |

## 夹具计划

- `scf_si_gamma/`（T04）：真实标量 eigen，数值 k 权重/占据。
- `bands_si_gamma/`：真实 Si line-path bands schema 1 和对应 eigen（权重/占据
  `unavailable`）。
- `bands_o2_spin/`：真实共线自旋 bands schema 2 和对应 eigen。
- 真实夹具包含输入、报告和 `.bands.dat`/`.eigen.dat`；不提交日志、投影、WFC、二进制状态、
  结构和赝势输入。报告中的机器相关绝对路径改为相对路径。
- 夹具来源、输入/输出和校验和在 R1 完成后记录。

## 执行证据

R0 阶段尚无实现测试；R1/R2 完成后在此记录目标测试、完整检查和夹具校验和。
