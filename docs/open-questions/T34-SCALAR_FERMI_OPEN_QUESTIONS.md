# T34-SCALAR_FERMI 开放问题

## T34-OQ-01：自旋文件是否画两条 Fermi 线

- 决定：不画两条。所有图形使用一个标量 Fermi 能，每张图只画一条参考线。
- 理由：用户明确要求使用标量值；通道值仍可在数据和解析结果中查看，但不作为绘图参考。

## T34-OQ-02：bands 文件没有标量字段时怎么办

- 决定：`bands plot` 从 ARES JSON 报告的 `summary.fermi_energy_ha` 取标量；独立
  API 没有显式标量时，先取数据标量，仍缺失才使用 up/down 平均。
- 理由：JSON 报告已经有标量 Fermi，且与 ARES 的 `scalar_fermi=display_mean_only`
  定义一致；不需要为了读取标量去解析 `.log`。

## T34-OQ-03：DOS/PDOS 用 target 还是 source

- 决定：优先标量 `target_fermi_energy_ev`，否则 `source_fermi_energy_ev`。
- 理由：与现有标量 DOS/PDOS 行为一致；不使用 target 的 up/down 通道值。
