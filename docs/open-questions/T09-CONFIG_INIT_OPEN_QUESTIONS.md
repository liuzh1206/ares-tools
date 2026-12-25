# T09-CONFIG_INIT 开放问题

- 当前阶段：已完成（R2）
- 设计：[T09-CONFIG_INIT 设计](../architecture/T09_CONFIG_INIT.md)

## 已解决

| 编号 | 问题 | 用户决定 |
| --- | --- | --- |
| CFI-Q1 | 自旋范围 | `NSPIN=1/2/4` + SOC + 初始磁化/角度 |
| CFI-Q2 | DFT+U/V 的 CLI | 物种/原子级 Hubbard + `VPAIRS` + DFTU formulation/projector |
| CFI-Q3 | vdW 范围 | 未指定时默认不写 `VDWCORR`；支持现代 D3/D3M；不支持 D2 的 C6/半径参数 |
| CFI-Q4 | hybrid/EXX 范围 | 只支持 `DFT`/`XCBACK`；不暴露 `[ADV.EXX]` 高级参数 |
| CFI-Q5 | 输出与路径 | 默认 `<task>.toml`（T30 后）；覆盖需 `--force`；`STRUCT`/`PPDIR` 相对输出 TOML |
| CFI-Q6 | 赝势默认 | 省略 `--species` 时按结构物种标签使用 `<LABEL>.upf`；`--pseudo-dir` 默认 `.`；不检查文件存在 |
| CFI-Q7 | 结构默认 | 省略 `--structure` 时读取当前目录 `ares.cell`；显式 `--outdir` 时读取其 `<prefix>.final.cell`/`final.cell` |
| CFI-Q8 | k 点 | `config init` 不设默认 k 点，必须提供 `--kpoints FILE|MODE` |
| CFI-Q10 | 直接 k 点参数 | 支持 `--kpoints automatic --grid ...` 等直接参数，不要求先运行 `kpoints generate` |
| CFI-Q9 | 模板注释 | 英文行尾注释；注释表集中维护；可选字段出现时才写；`#` 尽量对齐 |

## 开放

当前无开放问题。
