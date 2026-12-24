# T08-PLOTTING 状态

- 任务：`T08-PLOTTING`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`ea03117`
- 当前阶段：R1
- 第一个未完成阶段：R1
- 设计：[T08-PLOTTING 设计](../architecture/T08_PLOTTING.md)
- 测试矩阵：[T08-PLOTTING 测试](../testing/T08-PLOTTING_TESTING.md)
- 开放问题：[T08-PLOTTING 开放问题](../open-questions/T08-PLOTTING_OPEN_QUESTIONS.md)
- 用户决定：跳过 `T07-EXTRACT_OPTICS`；本轮只实现能带和 DOS/PDOS 绘图，光学绘图暂缓。

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、范围、绘图契约、CLI 和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 公共绘图、能带图、DOS/PDOS 图、CLI 和测试 | R0 | 目标测试通过，任务文档同步 | 进行中 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T05-EXTRACT_BANDS`：`BandData`/`EigenData` 数据模型。
- `T06-EXTRACT_DOS`：`DosData`/`PdosData` 数据模型。
- `T01-CLI_BASELINE`、`T04-INSPECT`：CLI/运行上下文。
- `matplotlib`：可选 `plot` extra；只由 plotting 入口按需导入。
- `T07-EXTRACT_OPTICS` 本轮跳过，不作为 T08 本轮依赖。

## 当前范围与实际缺口

- `plotting/*` 和 `bands plot`/`dos plot` 尚未实现。
- `core.fs` 尚无原子字节写入；图片保存需要复用现有覆盖/原子写策略。
- `optics plot` 和 T07 光学提取按用户要求暂缓。
- 不解析 `.bands.proj.dat`，不绘图投影能带。

## 已决定

- 默认输出 `bands.png`/`dos.png`；支持 PNG/PDF/SVG，覆盖需 `--force`。
- 默认只保存；`--show` 显式显示，无显示环境使用 Agg 且不弹窗。
- 能带可消费 `BandData`/`EigenData`；DOS 用 `--kind` 精确选择总 DOS/PDOS。
- 能带/DOS 的能量轴使用文件已有 eV 列；Ha-only Fermi 头按标准常量转换用于参考线。
- PDOS 只画通道；自旋通道按 `s_z` 分图，无 `s_z` 时单轴显示全部通道。

## 下一步

R1：实现公共绘图、能带图、DOS/PDOS 图、`bands plot`/`dos plot` CLI 和测试。
