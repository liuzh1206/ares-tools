# T14-KPOINTS_AUTO 设计

- 状态：已完成（R2）
- 任务：`T14-KPOINTS_AUTO`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 6.4 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 9 节、[任务拆分](TASKS.md)
- 范围：`kpoints generate --mode line --auto-path` 的 ASE 自动路径，覆盖非磁 1D/2D/3D
  晶体结构
- 非目标：磁空间群、磁高对称路径、primitive/standardized cell 转换、多段路径拼接、
  其他 k 点模式

## 1. CLI

在 T13 的 `kpoints generate` 上增加：

```text
arestools kpoints generate --mode line --npoints N --auto-path
                           --structure FILE
                           [--pbc PX PY PZ]
                           [-o FILE] [--force]
```

- `--auto-path` 只允许和 `--mode line` 一起使用，且不能与 `--path`/`--path-file` 同时出现。
- `--structure FILE` 和 `--npoints N` 在 `--auto-path` 时必填；结构必须是可读的 `ares.cell`。
- `--pbc` 是 periodic boundary conditions，三个 `0/1` 值分别对应晶格矢量 a/b/c；`1` 表示周期，
  `0` 表示隔离，至少一个方向为周期，默认 `1 1 1`。只有 `--auto-path` 接受它；2D 示例为
  `--pbc 1 1 0`，1D 示例为 `--pbc 1 0 0`。
- 输出片段和覆盖/源文件保护沿用 T13；结构文件也是受保护的输入源。
- 自动路径的 note 写 stderr，stdout 仍只输出 `[KPTS]` 片段。

## 2. 结构转换

1. 用 `ares.structures.read_structure` 读取并校验 `ares.cell`。
2. 取 `Structure.lattice_angstrom` 构造 ASE `Cell`；ASE 的 default bandpath 只需要晶格。
3. 结构读取器仍完整校验原子坐标/运动标志；T14 不另写结构解析器。
4. 不做 primitive cell、standardized cell 或超胞精简；传入什么晶胞，就使用该晶胞的 BZ。
5. 磁空间群不在范围；不读取 ARES 任务或报告。

## 3. ASE 路径行为

- 调用 `Cell.bandpath(pbc=...)` 获取 ASE 默认高对称路径和 `special_points`。
- 通过 `special_points` 的标签解析路径字符串，支持多字符标签（如 `M1`、`X1`）。
- 路径字符串含逗号分隔的断段时：
  - 只使用第一段连续路径；
  - 向 stderr 打印 note，说明段数、采用的段名和被忽略的其他段；
  - 不拼接断点；其他段由用户通过 T13 的手动 `--path` 提供。
- 非默认 `--pbc` 打印 note，显示实际周期性方向。
- 输出 `KMODE = 4`、`NKPTS` 和带 ASE 标签的 `KWKPATH`；不生成中间 k 点。
- 缺少 ASE 时不使用退出码 6；ASE 是基础依赖。

## 4. 模块接口

`ares/kpoints.py` 增加：

```text
ase_auto_path(structure, *, pbc=(1, 1, 1))
    -> (path_nodes, notes)
```

- `structure` 是 `ares.structures.Structure`；
- `pbc` 经 0/1 与“至少一个周期方向”校验；
- 返回的节点可直接交给现有 `build_fragment("line", npoints=..., path=...)`；
- note 由 CLI 以 `arestools: note:` 打印，业务函数不写 stderr；菜单把它显示为 `*** NOTE`，
  不参与 warning 的 `[y/N]` 默认值。

## 5. 错误与测试

- 非 `line` 使用 `--auto-path`、自动路径与手动路径混用、缺少结构/`npoints`、非自动路径使用
  `--structure`/非默认 `--pbc`：输入错误（3）。
- 结构不存在/不可读：I/O 错误（5）；结构格式错误：输入错误（3）。
- `--pbc` 不是三个 0/1 或全部为零：输入错误（3）。
- 测试 3D cubic、2D square/hex、1D line、含多字符标签的 monoclinic 路径，以及多段 note、
  pbc note、CLI 文件/源保护和正常输出。
- 不新增依赖；不调用 ARES；不生成完整配置。

## 6. 待确认

T14 无阻塞设计问题。后续如要支持多段路径的完整输出，需要独立设计多段表示方式，不能在本
任务内静默拼接。
