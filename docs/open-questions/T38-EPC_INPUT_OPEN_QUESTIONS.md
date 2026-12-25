# T38-EPC_INPUT 待确认项

- 状态：已决定
- 依据：[T38-EPC_INPUT](../architecture/T38_EPC_INPUT.md)

## 已决定

- 输入生成单独建任务，不扩展 T37 的结果后处理范围。
- 当前只支持 `dftCode=ares`；VASP/QE/ACNN 需要另行设计。
- `phonon`/`elph` 默认把 `structFile` 指向当前目录 `ares.toml`；`--from` 可指定并校验
  ARES TOML 源。`superconductor` 不使用结构源。
- 使用 ARES-EPC 的 89 个注册键做键名校验；核心工作流直填，其余键通过 `--set`。
- `calcType` 默认 `phonon`；默认方法分别为 `nondiagonal`/`MAD`；默认文件为
  `phonon.in`/`elph.in`/`superconduct.in`。
- `structFile` 写绝对路径，避免 ARES-EPC 按进程 cwd 解析时找不到源文件。
- 不读取已有 ARES-EPC 输入；不复制逐键默认值和完整科学校验。
- 一级菜单命名为 `ARES-EPC input generation`，放在 `Configuration check / apply` 之后；
  `ARES-EPC results` 只保留 EPC 结果后处理。

无未决问题。
