# T06-EXTRACT_DOS 开放问题

- 当前阶段：已完成（R2）
- 设计：[T06-EXTRACT_DOS 设计](../architecture/T06_EXTRACT_DOS.md)

## 已解决

| 编号 | 问题 | 决定 |
| --- | --- | --- |
| DOS-Q1 | `--spin` 在 DOS/PDOS 中如何生效 | 作为列/通道选择：`all` 保留全部列；`up`/`down` 仅用于自旋极化数据并只保留所选自旋列/通道；标量数据只允许 `all` |
| DOS-Q2 | 自旋选择是否保留总 DOS/积分态 | 不保留全自旋 total/integrated；需要时使用 `--spin all` |
| DOS-Q3 | PDOS 通道如何参与自旋选择 | 按通道 `s_z` 选择；存在无 `s_z` 通道或没有匹配通道时报错 |
| DOS-Q4 | `--kind` 默认值和文件种类不一致 | 默认 `total`；`--file` 必须与 `--kind` 一致，否则 ArtifactError（4） |
| DOS-Q5 | 输入产物选择 | 报告中的 `dos`/`pdos` 产物；不扫描目录，不使用能带/投影能带替代 |
| DOS-Q6 | 输出覆盖和源文件保护 | 复用 T05：默认拒绝覆盖，`--force` 才覆盖普通文件，不覆盖所选输入产物 |

## 开放

当前无开放问题。
