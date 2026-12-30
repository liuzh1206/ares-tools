# T38-EPC_INPUT 待确认项

- 状态：已决定
- 依据：[T38-EPC_INPUT](../architecture/T38_EPC_INPUT.md)

## 已决定

- 输入生成单独建任务，不扩展 T37 的结果后处理范围。
- 当前只支持 `dftCode=ares`；VASP/QE/ACNN 需要另行设计。
- `phonon`/`elph` 从 ARES TOML 源派生 `structFile`，`superconductor` 不使用结构源。
- 使用 ARES-EPC 的注册键做键名校验；核心工作流直填，其余键通过 `--set`。注册键数随
  上游更新：T38 时为 `7907333` 的 89 键，T44 已同步到 v1.0.0 的 88 键
  （`EpcInput.load` 同样校验，旧键报错）。
- `calcType` 默认 `phonon`；默认方法分别为 `nondiagonal`/`MAD`；默认文件为
  `phonon.in`/`elph.in`/`superconduct.in`。
- `structFile` 写相对输出文件所在目录的路径；ARES-EPC 按进程 cwd 解析，运行时从输出目录启动
  或保持相对路径有效。
- 已有 ARES-EPC 输入可通过 `EpcInput.load()` 读取后修改；不复制完整键表默认值和完整
  科学校验。
- 生成器按 `calcType` 写入常用默认配置，并默认打开常用 phonon/elph 后处理功能；功能/方法
  开关只补缺失的基础默认参数。显式值优先，`automatic` 默认值不伪造。`diagonal` phonon
  因 `qMeshFine` 必须显式给出，不自动打开热力学/DOS。
- 一级菜单命名为 `ARES-EPC input generation`，放在 NSCF/PAO 输入之后；
  `ARES-EPC results` 只保留 EPC 结果后处理。

无未决问题。
