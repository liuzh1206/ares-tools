# T08-PLOTTING 开放问题

- 当前阶段：已完成（R2；能带/DOS，光学暂缓）
- 设计：[T08-PLOTTING 设计](../architecture/T08_PLOTTING.md)
- 后续轴规则见 [T32-PLOT_AXES 开放问题](T32-PLOT_AXES_OPEN_QUESTIONS.md)。

## 已解决

| 编号 | 问题 | 决定 |
| --- | --- | --- |
| PLT-Q1 | 是否继续实现 T07/T08 光学 | 用户要求跳过 T07；T08 本轮只做能带/DOS/PDOS，光学提取和光学绘图暂缓 |
| PLT-Q2 | 默认图片路径和覆盖规则 | 默认 `bands.png`/`dos.png`；无后缀补 `.png`；PNG/PDF/SVG；覆盖需 `--force`；不覆盖源输入 |
| PLT-Q3 | 无显示环境 `--show` | 使用 Agg，不弹窗；仍保存文件；有显示环境且显式请求时才显示 |
| PLT-Q4 | `bands plot` 是否接受 `.eigen.dat` | 报告优先 `bands`，否则 `eigen`；EigenData 用 k_index 横轴，无节点线 |
| PLT-Q5 | PDOS 画哪些通道 | 画全部通道，不画 total PDOS；图例用 label+channel N；自旋按 s_z 分图，无 s_z 时单轴 |
| PLT-Q6 | 能带/DOS 的能量单位与 Ha-only Fermi | 轴使用文件已有 eV 列；Ha-only Fermi 用标准常量转换仅用于参考线，不回写数据 |
| PLT-Q7 | DOS 能量窗 | `--energy-window` + 必填 `--energy-unit ha|ev`；闭区间；窗内无数据报错；横轴仍为 eV |
| PLT-Q8 | plotting 模块边界 | 只消费 T05/T06 数据模型；不读原始文件；matplotlib 只在 plotting 入口惰性导入 |

## 开放

当前无开放问题。
