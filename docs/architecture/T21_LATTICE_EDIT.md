# T21-LATTICE_EDIT 设计

- 状态：已完成（R2）
- 任务：`T21-LATTICE_EDIT`
- 依据：[任务拆分](TASKS.md)、[总体设计](ARES_TOOLS_DESIGN.md)、
  [源码架构](SOURCE_ARCHITECTURE.md)、[ares.cell 结构格式](../guides/ARES_CELL.md)
- 范围：`ares.cell` 写回，结构/晶格编辑，`vc-relax` 晶格约束，以及对应 CLI/菜单入口
- 非目标：运行 ARES、任意晶格旋转/重构、CIF/POSCAR 输出、Wannier、PAO 和 optics

## 1. 目标

补齐结构读取之后的写回和常用二维材料结构编辑：

- 将 `Structure` 按 `ares.cell` 格式写回，保留物种顺序和逐轴运动标志。
- 生成整数倍超胞。
- 按 1-based 全局原子编号/范围固定原子，支持 `x`/`y`/`z` 任意方向组合。
- 沿指定晶格矢量（默认 c 轴）加真空层并居中。
- `align-z` 只表示二维材料沿 c 轴居中，不旋转晶格、不改变晶胞。
- 为 `vc-relax` 输入提供 `cell_dofree` 晶格自由度设置。

## 2. 数据模型与写回

### 2.1 写回接口

在 `ares/structures.py` 增加：

- `render_structure(structure: Structure) -> str`
- `write_structure(structure: Structure, path, *, force=False) -> None`

写出格式与 ARES 原生 `.cell` 写出一致：

- 第一行标题；空标题使用 `ARES structure`。
- 缩放固定为 `1.0`。
- 三行晶格向量使用 Å，数值以 `24.16e` 宽度输出。
- 物种标签行和计数行；要求 `species_indices` 按物种标签顺序连续分组。
- `Direct` 和分数坐标。
- 仅当至少一个运动标志为固定时，在每个原子行后写三个 `T`/`F` 标志；全自由时省略。
- 使用 `core.fs.write_text` 原子写入；默认拒绝覆盖，`--force` 显式允许覆盖，
  但 CLI 拒绝让输出路径等于输入结构文件。

### 2.2 操作模块

新增 `ares/structure_edit.py`，负责几何操作；`Structure` 仍是唯一结构模型：

- `supercell(structure, repeats)`：整数倍超胞；保持物种分组、坐标和逐轴标志。
- `fix_atoms(structure, atoms, axes)`：1-based 全局原子编号/范围；方向为 `x`/`y`/`z`
  的非空组合；只把选定轴置为固定。
- `vacuum(structure, thickness, axis=2)`：沿指定晶格矢量每侧增加指定 Å 厚度并居中。
- `align_z(structure)`：沿第三晶格矢量把原子居中，不改变晶胞。

超胞由本模块用整数索引和分数坐标计算，不依赖 ASE 的原子重排。真空层和 `align-z`
使用 ASE `Atoms.center` 的几何结果（按需导入 ASE），但不把 ASE `Atoms` 作为领域模型；
物种标签、原子顺序和运动标志始终由本包维护。`axis=2` 对应第三晶格矢量（c 轴），
`axis=0`/`1` 对应 a/b 轴；标准二维材料通常令 c 轴沿 Cartesian z，因此 `align-z` 仍固定
使用 c 轴。

## 3. CLI 与菜单

新增 CLI：

```text
arestools structure supercell INPUT -o OUTPUT --repeat NX NY NZ [--force]
arestools structure fix INPUT -o OUTPUT --atoms 1-3,5 --axes xyz [--force]
arestools structure vacuum INPUT -o OUTPUT --thickness 15 [--axis a|b|c] [--force]
arestools structure align-z INPUT -o OUTPUT [--force]
```

- `--axes` 接受 `x`/`y`/`z` 任意非空组合，默认 `xyz`。
- `--thickness` 单位为 Å，表示每侧厚度。
- `--axis` 选择 a/b/c 晶格矢量，默认 `c`。
- `--atoms` 只接受 1-based 全局原子编号，支持闭区间和逗号列表。
- 所有命令拒绝覆盖输入结构文件；输出由 `--force` 控制是否替换。

菜单新增 `Structure editing` 状态化表单：先选 `Structure file`，摘要中持续显示当前结构文件，
再选 Supercell、Fix atoms、Vacuum layer 或 Center along z。每个操作打开自己的状态化表单，
保留参数、output 和 overwrite 设置；命令失败时留在该操作表单并显示 CLI 诊断，成功执行后
退出菜单。每个操作打印等价命令行并调用同一个 CLI。菜单默认输出名为
`supercell.cell`、`fix.cell`、`vacuum.cell`、`center.cell`；CLI 仍由 `-o` 显式指定输出。

## 4. vc-relax 晶格约束

- `config init --cell-dofree` 和内部 derive（由 `nscf`/PAO 使用）的 `cell_dofree` 支持 ARES 的
  `cell_dofree`：`all`、`x`、`y`、`z`、`xy`、`xz`、`yz`、`xyz`、`shape`、`volume`、
  `2dxy`。
- 仅 `vc-relax` 目标接受该选项；其他目标明确拒绝。
- 选项来自 `ares/vocabulary.py` 的 `cell.cell_dofree` 枚举；生成的 TOML 通过词表写出
  数字 `CELLDOF` 编码。
- 输入文件生成菜单在 Advanced 中提供晶格约束项；Create from existing config 在目标为
  `vc-relax` 时询问 `cell_dofree`。

## 5. 验收与测试

- 写回后重新解析保持标题、晶格、物种分组、分数坐标和逐轴标志；全自由输入不额外写标志。
- 超胞原子数、晶格和坐标正确，物种仍按标签分组。
- `fix` 支持方向组合，未选中轴和未选中原子保持不变。
- `vacuum` 默认沿 c 轴、可切换 a/b 轴，每侧厚度和居中结果正确；`align-z` 不改变晶胞。
- 结构菜单持续显示当前结构文件，切换操作后无需重新选择。
- 输出默认拒绝覆盖，输入文件不被写回覆盖。
- vc-relax 的 `--cell-dofree` 在 CLI 和菜单中可用，非 vc-relax 被拒绝。
- 真实结构夹具往返、CLI 退出码和菜单等价命令行均有测试。
