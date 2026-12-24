# T16-SCHEMA_HARDENING 状态

- 任务：`T16-SCHEMA_HARDENING`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`968fa25`
- 当前阶段：R0（进行中）
- 第一个未完成阶段：R1
- 设计：[T16-SCHEMA_HARDENING 设计](../architecture/T16_SCHEMA_HARDENING.md)
- 测试矩阵：[T16-SCHEMA_HARDENING 测试](../testing/T16-SCHEMA_HARDENING_TESTING.md)
- 开放问题：[T16-SCHEMA_HARDENING 开放问题](../open-questions/T16-SCHEMA_HARDENING_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 夹具/负例审计范围、打包计划和测试计划 | `main` 基线 | 设计冻结 | 进行中 |
| R1 | 元数据/打包测试、开发依赖和验证证据 | R0 | 构建安装通过，审计记录完整 | 待开始 |
| R2 | 文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T04-INSPECT`、`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`：真实夹具和解析器。
- `T07-EXTRACT_OPTICS`：用户跳过，optical 解析器和夹具不作为本任务依赖。
- `T15-CI_MATRIX`：Python 3.11/3.12/3.13 矩阵与基础安装。

## 当前范围与缺口

- 夹具/解析器正例与负例已有覆盖，T16 需要复核并形成矩阵。
- 尚无 wheel/sdist 的干净环境安装证据；开发依赖未声明 `build`/`twine`。
- optics 解析器未实现（按用户要求跳过），不能为其伪造夹具或正例。

## 下一步

R0 冻结审计与打包范围；R1 补元数据测试、构建/安装验证并记录。
