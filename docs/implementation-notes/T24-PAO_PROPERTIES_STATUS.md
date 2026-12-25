# T24-PAO_PROPERTIES 状态

- 任务：`T24-PAO_PROPERTIES`
- 阶段：已完成（R2）
- 设计：[T24-PAO_PROPERTIES 设计](../architecture/T24_PAO_PROPERTIES.md)
- 测试矩阵：[T24-PAO_PROPERTIES 测试](../testing/T24-PAO_PROPERTIES_TESTING.md)
- 开放问题：[T24-PAO_PROPERTIES 开放问题](../open-questions/T24-PAO_PROPERTIES_OPEN_QUESTIONS.md)
- ARES 基线：`ARES2026@d9745854e`（2026-12-25）

## 范围

PAO 投影、PAO U/V 迭代求解、PAO 性质计算三阶段的输入生成；`properties` 阶段读取
projection 输入并只生成独立 `ares-pao` 输入。

## 阶段表

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| R0 | 三阶段命名、直接参数契约、入口和测试矩阵 | 已完成 |
| R1 | 词表、三个阶段 CLI/菜单、直接参数和测试 | 已完成 |
| R2 | 用户文档、任务记录、全量检查和验收记录 | 已完成 |

## 实现结果

- `ares/vocabulary.py`：登记 ARES2026 当前 125 个 PAO 字段别名、73 个布尔路径和新增整数
  枚举表。
- `ares/pao.py`：分离投影、U/V 求解和性质字段；校验来源模型、阶段意图和性质任务；
  按 ARES2026 默认值补入选中性质任务的基础参数（显式值优先）；投影/U/V 也补常用投影和
  ACBN0/eACBN0 默认参数。
- `ares/input_comments.py`：PAO 生成输入带字段注释；枚举字段写出数值码含义。
- T27 后续同步：`pao_sparse` 不再按 run-only 删除；`pao_hrs_full_fft` 和模型变换计入
  standalone post-processing；projection/U-V 拒绝这些设置。
- `ares/config.py`：新增 projection/U/V 意图校验及 `generate_pao_config`；来源 PAO 路径
  按输出目录重定位。
- `cli/main.py`：新增 `pao projection`、`pao uv`、`pao properties`；PAO 设置使用直接选项，
  `properties` 只生成 `ares-pao` 输入。
- `cli/menu/`：在 `NSCF / PAO input generation` 菜单内直接新增三个状态化表单；PAO properties
  增加 `Function parameters` 子菜单，按功能组暴露全部直接参数并显示 ARES 默认值；菜单命令
  预览改为多行形式；生成前确认和 warning 预检、字段/摘要状态颜色沿用 T20。
- 移除 PAO 片段文件入口、`--program` 目标选择和主程序 run 性质入口。

## 验证

- `tests/test_pao_properties.py`：`36 passed`。
- `tests/test_pao_input.py`：`11 passed`。
- `tests/test_cli.py`：`86 passed`。
- `tests/test_vocabulary.py`：`47 passed`。
- 全量测试：`984 passed`。
