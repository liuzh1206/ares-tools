# T39-PAO_PLOTS 设计

- 状态：已完成
- 任务：`T39-PAO_PLOTS`
- 依据：ARES2026 `crates/ares-pao/src/pao/output/` 的 PAO 结果写出器；
  `docs/architecture/P2_T29e_Pao_PAOfLOW_Full_Path_Alignment.md` 的表头清单；
  当前 `results/pao.py`、`plotting/optics.py`、`tests/fixtures/pao/`
- 相关设计：[T37-EXTENDED_POSTPROCESS](T37_EXTENDED_POSTPROCESS.md) R2/R4
- 后续 y 轴比例更新：PAO `eps`/`sigma` 图新增显式 `--yscale linear|log|symlog`（默认
  `linear`）和 `--linthresh`（`symlog` 默认 `0.1`）；`log` 要求所选面板数据全为正，
  `symlog` 用于过零或负值数据。`log`/`symlog` 的主刻度以 `10^x` 形式标注（`symlog`
  另含 `0` 和负数 `-10^x`），并增加小刻度；默认可视主刻度不足或数据落在默认线性区时，
  自动补充适合当前范围的主/次刻度，主刻度仍保持 `10^x` 形式。纵轴标签不追加比例名。
  菜单在 `eps`/`sigma` 时显示 `Y scale` 和（`symlog` 时的）`Symlog linthresh`。
- 范围：为 `ares-pao` 文本结果提供独立的 PAO 绘图模块，按结果类型分派并补齐当前
  `pao plot` 缺失的类型
- 非目标：解析新的 PAO 模型或二进制结果；运行 `ares-pao`；增加依赖；改变
  `pao extract` 的表头/schema 规则；把 PAO 图塞进 ARES 原生 `plot_optics`

## 1. 架构

拆分为 `src/ares_tools/plotting/pao/` 子包（`__init__.py`、`_helpers.py`、`optical.py`、
`transport.py`、`topology.py`），对外保持原有导出。`plotting/optics.py` 只保留 ARES
原生光学，不再接收 `PaoEpsData`。`plotting/__init__.py` 导出 PAO 公开绘图函数。

`pao plot` 只负责定位和分派，按 `kind` 调 PAO 自己的绘图函数；`PAO_PLOT_KINDS` 由
可绘图种类注册表产生。现有 `bands`、`bands-eigen`、`dos`、`eps` 的行为保持不变，但
统一经过 PAO 绘图入口。`pdos-manifest` 是元数据，不绘图；`cond_*`/`linresp.*` 作为
参数化表单独处理，不伪装成普通 kind：它们进入 `PAO_ALL_PLOT_KINDS` 供 `--kind` 和
菜单选择。输入配置会给出 `pao_conductivity_components`、`nspin`、
`pao_linear_response_kind`、`pao_linear_response_components` 等参数；参数化类型从这些
配置推导文件名集合，而不是做模糊搜索。目录模式可用 `--component`/`--spin` 过滤
`cond`，用 `--label` 过滤 `linresp`；`--file` 保留为单表覆盖入口。`cond` 的 spin 是
ARES 的 0 基文件名后缀：`nspin=2` 生成 `_0`/`_1`，`nspin=1/4` 生成单个 `_0`
（ARES2026 `spin_channels` 与电导 spin 循环）。

## 2. 类型矩阵

| 家族 | kind | 计划图型 |
| --- | --- | --- |
| 带/DOS | `bands`、`bands-eigen`、`dos` | 沿用现有能带、总 DOS 规则 |
| 投影/分波 | `pdos`、`pbands`、`bocc` | PDOS 通道曲线；投影带按路径/能量和权重；带-轨道占据图 |
| 光谱 | `eps`、`sigma`、`derived`、`jdos`、`emissivity`、`emist` | `eps`/`sigma` 每个分量和实/虚部独立面板；其余分组光谱、JDOS、方向发射率、温度发射率 |
| 输运 | `transport`、`sigma-dc`、`hall`、`nernst`、`mobility` | 单点分量图；`(T, mu)` 网格热图或选定切片 |
| 拓扑/响应 | `berry`、`chern`、`wilson`、`weyl`、`hall-ac`、`polarization` | k 图/热图、WCC 曲线、点阵散点、能量/方向图 |
| 参数化 | `cond_*`、`linresp.*` | 能量曲线；从输入配置推导文件集合，可用 `--component`/`--spin`/`--label` 过滤 |

多轴表不猜默认物理切片：`(T, mu)` 表默认按表头给出的两轴画热图，并允许用显式轴值或
列选择器切到一维曲线；拓扑表按表头给出的 `k1/k2`、`k2/wcc`、`band/energy` 等轴画图。
具体列名和默认选择在实现前用真实输出表头冻结。

## 3. CLI/菜单

`pao plot` 的 `--kind` 接受全部可绘图 kind，可重复；`--file` 由文件头识别种类且只搭配
一个 kind。`eps`/`sigma` 保留 `--component`/`--part`；`--component all --part both`
按 `(分量, 实/虚部)` 生成 12 个独立面板，每个面板有独立纵轴；`--part real|imag` 只画
对应部分；`sigma` 等复杂表按需要增加选择器，但不改变现有选项语义。
`eps`/`sigma`/`optics plot` 均支持 `--yscale linear|log|symlog`（默认 `linear`）、
`--linthresh VALUE`（`symlog` 的线性区半宽，默认 `0.1`）和 `--diagonal-only`（`--component all` 时仅画 `xx/yy/zz`）。
`pao plot` 同时支持 `--energy-window MIN MAX`（用于 PAO `bands`/`dos` 并透传报告 `fermi_energy_ha`），
以及公共绘图样式选项 `--figsize WIDTH HEIGHT`、`--dpi DPI`、`--title TEXT`。`log` 只在所选面板数据全部大于 0 时允许，否则
报错并提示改用 `symlog` 或 `linear`；`symlog` 用于 ε₁/σ₁ 过零或变负、以及跨数量级的
数据。非 `eps`/`sigma` 的 kind 不支持非默认 y 轴比例；多 kind 执行时只对
`eps`/`sigma` 面板应用。`--linthresh` 只能和 `--yscale symlog` 一起使用。
`pao plot` 的 `eps`/`sigma` 菜单选择器在其 `Component`/`Part` 之后增加 `Y scale`，
选择 `symlog` 后再显示 `Symlog linthresh`。
普通 kind 的 `--dir` 定位仍走 `resolve_data_source`；`cond`/`linresp` 的位置由
`resolve_result_root` 从输入配置的 prefix/outdir 解析，再用参数集合构造文件名。菜单的
PAO result plot 使用同一 kind 注册表，并按所选 kind 只显示相关选择器：`eps`/`sigma`
显示 `Component`/`Part`/`Y scale`/`Symlog linthresh`（后者仅在 `symlog` 时显示），
`cond` 显示 `Component`/`Spin`，`linresp` 显示 `Label`，
`sigma-dc`/`hall`/`nernst`/`mobility` 显示 `Column`/`Temperature`/`Mu`；读取输入配置后只
列出输入启用的受支持 kind，用编号和 `1,2`/`1-3` 这类范围多选（T42）。多 kind 时显示
所选 kind 相关字段的并集；`--file` 模式在 kind 未确定前保留全部选择器。多 kind 时每
kind 生成一张默认名图片，`-o` 为输出目录。

## 4. 测试

- 现有 `bands`/`bands-eigen`/`dos` 行为回归；`eps`/`sigma` 验证按分量和实/虚部独立分面板
  及独立纵轴。
- `eps`/`sigma` 的 `linear`/`log`/`symlog` 选项验证比例、默认值和刻度；`log` 对
  非正数据、`--linthresh` 与非 `symlog` 组合、非光学 kind 使用非默认比例都要报错。
  验证 `log`/`symlog` 的主刻度为 `10^x`、小刻度存在，以及窄范围/线性区的刻度回退。
- 每个新增家族至少一个 ARES 表头夹具和一张冒烟图；已有真实输出的家族复用真实夹具，
  其余使用按 ARES2026 写出器表头生成的紧凑 schema 夹具，并在测试文档注明来源。
- 多轴表的默认图型、切片参数和列不存在错误都要覆盖。
- 所有图只做展示，不重算物理量；`--force`、`--show`、默认文件名沿用绘图公共规则。
