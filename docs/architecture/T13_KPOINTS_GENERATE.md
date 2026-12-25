# T13-KPOINTS_GENERATE 设计

- 状态：已完成（R2）
- 任务：`T13-KPOINTS_GENERATE`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 6.2/6.3 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 9 节、[任务拆分](TASKS.md)
- 范围：`kpoints generate` 的明确模式、`ares/kpoints.py` 的片段生成，以及 `config check` 对
  `mode = reduced` 的本地校验
- 非目标：不实现 ASE 自动高对称路径（`T14-KPOINTS_AUTO`），不实现全局/用户级默认配置，
  不调用 ARES，不把 k 点片段写成完整 `ares.toml`

## 1. CLI

```text
arestools kpoints generate --mode gamma|automatic|spacing|reduced|explicit|line
                           [--grid Nx Ny Nz]
                           [--spacing VAL]
                           [--generators TEXT]
                           [--points FILE]
                           [--shift SX SY SZ]
                           [--path TEXT | --path-file FILE]
                           [--npoints N]
                           [-o FILE] [--force]
```

- `--mode` 必填；`--output` 默认 `-`，结果写 stdout；`-o FILE` 写片段文件。
- 文件输出默认拒绝覆盖；只有 `--force` 才替换普通文件，使用原子替换。
- 输出路径与 `--points`/`--path-file` 源文件相同（即使有 `--force`）时拒绝写入。
- `--grid` 为三个正整数；`--spacing` 为有限正数；`--npoints` 为正整数。
- `--shift` 为三个数：
  - `automatic`/`spacing` 只允许 `0` 或 `1`；
  - `reduced` 允许三个有限数；
  - 其他模式不接受 `--shift`。
- 模式专属参数不得混写；多余参数报输入错误。用法错误由 argparse 返回 2，内容/文件格式错误
  返回 3，读文件失败返回 5。
- T14 再增加 `--auto-path`、`--pbc` 和结构输入；本任务不注册这些选项。

## 2. 输入格式

### 2.1 手动 line 路径

- `--path TEXT`：节点以 `;` 分隔；每个节点是 `label:x,y,z` 或 `x,y,z`。
- `--path-file FILE`：每个非空、非 `#` 注释行一个节点；空行忽略；节点语法同上。
- 标签可省略；标签非空、坐标必须是三个有限数；标签只用于输出，不参与坐标连续性判断。
- 至少两个节点；相邻节点的三个坐标不能全部重合。
- `|` 表示断开的路径段。工具必须报错并提示拆分为多个任务，不能把断点连接成新路径。
- 不支持自动寻找高对称点；坐标范围和标签语义由用户负责。

### 2.2 explicit 点文件

- `--points FILE` 是 UTF-8 文本；每行一个点，空行和 `#` 注释忽略；行尾 `#` 注释也允许。
- 每行是 `kx ky kz weight`，数值之间用空白或逗号分隔；必须恰好四个有限数。
- weight 必须严格为正，所有权重之和在 `1e-9` 内等于 1；工具不自动归一化。
- 至少一个点；格式错误、权重非法或总和不为 1 时报输入错误。

### 2.3 reduced 生成矩阵

- `--generators TEXT` 是三行三列的生成矩阵；行用 `;` 分隔，元素用逗号或空白分隔。
  例如 `"0,0.125,0.125;0.125,0,0.125;0.125,0.125,0"`。
- 矩阵必须是有限、非奇异的 3×3 矩阵；工具只做这些本地检查，不计算 HNF、IBZ 或约化后的
  点列。
- `--shift` 是三个有限数；省略时由 ARES 使用默认零偏移。

## 3. 片段输出

输出只包含一个 `[KPTS]` section，统一使用 ARES 大写名称和数字 `KMODE`：

| 模式 | `KMODE` | 输出字段 |
| --- | --- | --- |
| `gamma` | 0 | 无其他字段 |
| `automatic` | 1 | `KGRID`；可选 `KSHIFT` |
| `spacing` | 2 | `KSPACING`；可选 `KSHIFT` |
| `reduced` | 5 | `KGEN`；可选 `KSHIFT` |
| `explicit` | 3 | `KPOINTS` |
| `line` | 4 | `NKPTS`、`KWKPATH` |

- line 的 `NKPTS` 是每段区间数（ARES 语义），不是总点数；工具不生成中间点。
- 路径节点标签可省略；输出保留坐标顺序和节点标签。
- 输入文件注释不要求保留；生成片段由共享 TOML 渲染器输出，双层数组逐项换行，并由 ARES
  TOML/词表加载器接受。
  带标签和无标签混用的 line 数组按 ARES 的节点语义处理；严格同构数组的通用 TOML
  解析器可能不接受该混合数组。
- `reduced` 只输出 ARES 的生成格点描述，不输出约化后的 `explicit` 点列。
- 不根据 `use_symmetry` 修改 k 点列表；不猜测网格、路径或权重。

## 4. 模块接口

`ares/kpoints.py` 提供：

- `parse_manual_path(text)` / `read_manual_path(path)`：解析手动路径，返回节点列表。
- `parse_explicit_points(text)` / `read_explicit_points(path)`：解析显式点文件。
- `parse_generators(text)`：解析 reduced 的 3×3 矩阵。
- `build_fragment(mode, *, grid=None, shift=None, spacing=None, generators=None,
  points=None, npoints=None, path=None)`：校验并返回内部规范的 `kpoints` 字典。
- `render_fragment(fragment)`：通过 `ares.vocabulary` 转换并用 `toml` 渲染为 `[KPTS]` 片段。

输入解析失败抛 `InputError`；文件读取失败抛 `FileIOError`；CLI 只负责参数、输出路径和退出码，
不复制校验或 TOML 拼装逻辑。T14 可在同一模块增加 ASE 自动路径入口。

## 5. `config check` 的 reduced 同步

- `mode = reduced` 允许 `mode`、`generators`、`shift`；`generators` 必填。
- `generators` 检查为 3×3 有限数矩阵且行列式非零；`shift` 若存在为三个有限数。
- 不检查 HNF/commensurability、IBZ 点列、权重、对称性操作或 ARES 实际运行能力；这些仍由
  ARES 或后续任务负责。
- 移除此前“`reduced` 暂不检查”的短路；其他模式的已知字段不允许列表保持不变。
- `bands`/`nscf` 仍只接受 `line` 或 `explicit` 采样。

## 6. 错误与测试

- 用法错误：argparse 退出 2；路径/点/矩阵/模式组合错误抛 `InputError`（3）；文件不存在或
  不可读写抛 `FileIOError`（5）。
- 测试覆盖六种模式、权重/矩阵/路径校验、模式混用、文件与 stdout 输出、覆盖保护、源文件
  保护、断点拒绝、相邻节点重合、CLI 退出码和 `config check` 的 reduced 正/负例。
- 不新增外部依赖；不调用 ARES；不写完整配置。

## 7. 待确认

T13 无阻塞设计问题。T14 的 ASE 自动路径、`--pbc`、结构输入和多段路径选择另行记录在
`T14-KPOINTS_AUTO`，不改变本任务的六种明确模式。
