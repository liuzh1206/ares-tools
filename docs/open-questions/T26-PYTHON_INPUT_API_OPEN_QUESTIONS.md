# T26-PYTHON_INPUT_API 开放问题

- 设计：[T26-PYTHON_INPUT_API](../architecture/T26_PYTHON_INPUT_API.md)
- 状态：已完成（R1）

### T26-OQ-01：路径语法

- 决定：使用点分 ARES 块/键名，表数组索引用 `[n]`；同时接受名称与整数组成的序列。
- 理由：点分路径能直接对应 ARES 块和键，读写都短；序列形式避免动态构造路径时拼字符串。
- 影响：`set`、`get`、`append`、`remove` 共用该路径规则。

### T26-OQ-02：未知字段

- 决定：`set` 等写入路径只接受当前 ARES 词表中的名称；从文件读入的未知字段保留并报告。
- 理由：避免拼写错误把未知字段写进可运行输入；词表是 ARES 名称的唯一来源。
- 影响：需要新增 ARES 名称时先更新 `ares/vocabulary.py`；未知输入仍可读写其余已知字段。

### T26-OQ-03：自动建块与数组

- 决定：缺失的中间表自动创建；表数组不自动补空条目，必须先 `append`。
- 理由：满足“模板里没有对应块就自动加上”，同时避免生成缺字段的空 `[[SPEC]]`。
- 影响：索引越界会报错并提示先用 `append`。

### T26-OQ-04：写出检查

- 决定：`AresInput.write` 默认调用本地 `config check`，有 error 就拒绝写文件；可用
  `validate=False` 跳过。`validate()` 单独返回报告。
- 理由：写出前尽早暴露缺少必要键、类型或取值问题；本地检查仍不等于 ARES 的完整校验。
- 影响：`check_config` 内部检查逻辑抽成文档级入口，CLI/文件检查行为不变。

### T26-OQ-05：PAO 性质模板

- 决定：新增 `build_pao_config`，`AresInput.from_pao_properties` 是不写文件的模板入口；
  `generate_pao_config` 的既有 CLI 行为不变。
- 理由：用户要求模板构造不限于 init/derive，也不应为了拿对象先写临时文件。
- 影响：`build_pao_config` 与 `generate_pao_config` 共享同一个准备函数。

### T26-OQ-06：教程与开发者文档

- 决定：README、PyPI 说明和 USAGE 中的交互菜单段落保持“怎么用”的教程口径；新增
  `docs/guides/PYTHON_API.md`，并在 README 增加开发者文档入口。
- 理由：用户要求审查教程，并把面向用户的教程和面向开发者的说明分开。
- 影响：实现细节留在架构/实现/测试任务文档；用户文档只保留操作步骤和行为。
