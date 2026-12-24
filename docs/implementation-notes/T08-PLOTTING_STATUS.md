# T08-PLOTTING 状态

- 任务：`T08-PLOTTING`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`ea03117`
- 当前阶段：已完成（R2；能带/DOS，光学按用户要求暂缓）
- 第一个未完成阶段：无
- 设计：[T08-PLOTTING 设计](../architecture/T08_PLOTTING.md)
- 测试矩阵：[T08-PLOTTING 测试](../testing/T08-PLOTTING_TESTING.md)
- 开放问题：[T08-PLOTTING 开放问题](../open-questions/T08-PLOTTING_OPEN_QUESTIONS.md)
- 用户决定：跳过 `T07-EXTRACT_OPTICS`；本轮只实现能带和 DOS/PDOS 绘图，光学绘图暂缓。

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、范围、绘图契约、CLI 和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 公共绘图、能带图、DOS/PDOS 图、CLI 和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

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

## 实现结果（R1）

- `core.fs` 增加 `write_bytes`，图片保存复用原子替换和默认拒绝覆盖策略。
- `plotting._common` 实现图片路径/格式解析、matplotlib 惰性导入、Agg/显示边界、保存和
  Fermi 参考线用 Hartree-to-eV 常量。
- `plotting.bands.plot_bands` 实现 `BandData`/`EigenData` 能带图、节点/Fermi/自旋子图。
- `plotting.dos.plot_dos` 实现总 DOS、自旋总 DOS、PDOS 通道、自旋 PDOS、能量窗和 Fermi 线。
- `bands plot` 和 `dos plot` CLI 实现默认输出名、`-o`、`--force`、`--show`、`--outdir`、
  `--kind`、能量窗、源输入保护和可选依赖退出码。
- matplotlib 缺失时核心导入、提取和 CLI 帮助保持可用，绘图命令退出 6 并给出安装提示。
- 真实 T05/T06 夹具用于 Agg smoke tests；PNG/PDF/SVG 和无显示/缺失依赖路径已覆盖。
- T08 目标测试：`48 passed`；全量：`332 passed`。
- R0 提交：`00d8fa5 docs(plotting): record T08 bands and DOS plotting contract`。
- R1 提交：`53c3dba feat(plotting): plot bands and DOS with optional matplotlib`。

## 下一步

任务已关闭；下一任务为 `T09-CONFIG_INIT`。T07/T08 光学部分继续按用户要求暂缓。
