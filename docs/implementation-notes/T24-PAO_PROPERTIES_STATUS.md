# T24-PAO_PROPERTIES 状态

- 任务：`T24-PAO_PROPERTIES`
- 阶段：已完成（R2）
- 设计：[T24-PAO_PROPERTIES 设计](../architecture/T24_PAO_PROPERTIES.md)
- 测试矩阵：[T24-PAO_PROPERTIES 测试](../testing/T24-PAO_PROPERTIES_TESTING.md)
- 开放问题：[T24-PAO_PROPERTIES 开放问题](../open-questions/T24-PAO_PROPERTIES_OPEN_QUESTIONS.md)
- ARES 基线：`ARES2026@762b363c3`（2026-12-24）

## 范围

从已有 PAO 模型输入生成主程序性质输入和独立 `ares-pao` 文件模式输入。

## 阶段表

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| R0 | 设计、字段/模式契约、入口和测试矩阵 | 已完成 |
| R1 | 词表、PAO 片段、`pao run/files`、菜单和测试 | 已完成 |
| R2 | 用户文档、任务记录、全量检查和验收记录 | 已完成 |

## 实现结果

- `ares/vocabulary.py`：登记 ARES2026 当前 125 个 PAO 字段别名、73 个布尔路径和新增整数
  枚举表。
- `ares/pao.py`：分离模型组装、run-only 和后处理字段；校验 PAO 模型来源、片段合并、
  文件模式字段移除和至少一个后处理任务。
- `ares/config.py`：新增 `generate_pao_config`；来源/片段的 PAO 路径按输出目录重定位；
  `config derive --task pao`/`--attach-pao` 支持 `--pao-file` 当前字段片段。
- `cli/main.py`：新增 `pao run` 与 `pao files`，支持 `--pao-file` 和常用性质直接开关。
- `cli/menu.py`：新增顶级 `PAO input generation` 入口和两个状态化表单。
- 文件模式移除来源投影、ACBN0/eACBN0、restart、Hubbard-card 和 sparse 字段；片段显式
  提供这些字段时拒绝；源 `control.calculation` 保持 `pao`，不生成 SCF/NSCF 任务。

## 验证

- `tests/test_pao_properties.py`：`11 passed`。
- `tests/test_pao_input.py`：`13 passed`。
- `tests/test_cli.py`：`60 passed`。
- `tests/test_vocabulary.py`：`46 passed`。
- 全量测试：`747 passed`。
