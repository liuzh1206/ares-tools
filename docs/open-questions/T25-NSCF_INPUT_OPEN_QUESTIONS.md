# T25-NSCF_INPUT 开放问题

- 设计：[T25-NSCF_INPUT](../architecture/T25_NSCF_INPUT.md)
- 状态：已完成（R1）
- 结论：无阻塞项。

### T25-OQ-01：菜单第 1、2 项的名称

- 决定：第 1 项为 `SCF/relax input generation`（覆盖 scf/relax/vc-relax/md），第 2 项为
  `NSCF / PAO input generation`（覆盖 nscf/bands/dos/pdos/optics）。
- 理由：两项都是输入文件生成；`config check`/`apply` 从原配置菜单独立为
  `Configuration check / apply`。
- 影响：顶层菜单第 1～10 项的编号和文案全部同步。

### T25-OQ-02：是否保留 `config derive`

- 决定：不保留。删除 `config derive` CLI 和菜单 Create new input，其余固定势输入生成
  合并到 `nscf`。
- 理由：用户确认无需兼容；所有固定势任务使用统一入口。
- 影响：`bands`/`dos`/`pdos`/`optics` 的输入生成不再有独立 `config derive` 入口；内部
  `derive_config` 仅作为 `nscf`/PAO 实现细节保留。

### T25-OQ-03：NSCF 表单是否支持 PAO 附加和 optics

- 决定：支持。`nscf` 任务的 Attach PAO 与直接 PAO 设置沿用 T23；`optics` 任务显示
  optics 设置。
- 理由：避免 NSCF 独立后丢失 T23/T22 能力。
- 影响：`nscf` CLI 和菜单表单都按 calculation 显示对应选项。

### T25-OQ-04：optics 应是 SCF/NSCF 开关还是独立计算

- 决定：ARES 原生 optics 是独立 `CalculationKind::Optics`（CALC=11）的固定势任务；
  不把它做成 SCF/NSCF 布尔开关，而是放入 `nscf` 命令的 `--task optics`。
- 理由：ARES 通过 `calculation = optics` 和 `[optics]` 参数块运行线性光学；PAO 的
  `pao_optics` 是另一套性质开关。
- 影响：`optics` 输入仍写 `CALC=11`；需要 SCF 来源，不能写 `SAVEEIG`。

### T25-OQ-05：k 点片段还是直接生成

- 决定：直接生成是主入口；菜单的 `K-points` 字段直接收集 mode 和参数，CLI 的
  `--kpoints` 接受 mode 或补充片段文件。`nscf` 接受全部模式，`bands` 要求 line 或
  explicit 直接 k 点；片段仍可用于兼容/补充；`dos`/`pdos`/`optics` 默认复用源网格。
- 理由：片段是补充能力，不应成为任何生成功能的前置要求。
- 影响：`nscf` 增加 `--kpoints MODE` 的直接 k 点参数；菜单字段叫 `K-points`，
  不再显示 `K-point fragment file (required ...)`；直接 k 点源文件参与输出覆盖保护。
