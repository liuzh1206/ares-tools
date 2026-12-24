# T03-STRUCTURES 测试矩阵

- 当前阶段：R0（测试尚未执行）
- 设计：[T03-STRUCTURES 设计](../architecture/T03_STRUCTURES.md)
- 状态：[T03-STRUCTURES 状态](../implementation-notes/T03-STRUCTURES_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| T03-A1 | 有效 Direct 文件 | 标题、晶格、物种、分数坐标、运动标志解析正确 | 有效夹具测试 | Pending |
| T03-A2 | 有效 Cartesian 文件 | 缩放和 Cartesian→分数坐标转换正确 | 有效夹具测试 | Pending |
| T03-A3 | 注释与空行 | 标题后空行/`#` 注释不改变字段顺序和值 | 有效夹具测试 | Pending |
| T03-A4 | 运动标志 | 支持 0/1、F/T、混合轴、省略全自由、Selective dynamics 行 | 有效/无效用例 | Pending |
| T03-A5 | 物种和原子数 | 标签非空唯一、原子数与标签数一致、物种下标正确 | 有效/无效用例 | Pending |
| T03-A6 | 缩放与晶格 | 单个正有限缩放；拒绝负/零/三数值缩放和非有限值；拒绝退化晶格 | 无效用例 | Pending |
| T03-A7 | 坐标校验 | 坐标数、数值有限性、坐标模式、行尾多余内容 | 无效用例 | Pending |
| T03-A8 | 单位 | 输入 Å 转换为内部 Bohr；Å/分数/Cartesian 派生属性一致 | 单位测试 | Pending |
| T03-A9 | 错误定位 | 格式错误带原始行号、字段和原因；退出码 3 | 错误路径测试 | Pending |
| T03-A10 | 只读与 I/O | 不改源文件；文件不存在/不可读为 `FileIOError`（退出码 5） | 文件测试 | Pending |
| T03-A11 | 夹具 | valid/invalid `ares.cell` 夹具及来源说明 | `tests/fixtures/structures/` | Pending |
| T03-A12 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | R2 执行记录 | Pending |

## 执行证据

待 R1/R2 执行后补充命令、实际输出和 PASS/FAIL 结论。
