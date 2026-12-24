# 项目路线图（Roadmap）

- 更新日期：2026-12-24
- 当前发布版本：`0.1.0`（PyPI 与 TestPyPI，**项目骨架，功能未实现**）
- 依据：[设计方案](architecture/ARES_TOOLS_DESIGN.md)第 11 节、
  [软件架构](architecture/SOFTWARE_ARCHITECTURE.md)、
  [设计待确认项](open-questions/DESIGN_OPEN_QUESTIONS.md)
- 说明：版本号是建议的发布节奏，可按实际完成情况调整；每个开发任务按
  [AI 开发流程](AI_END_TO_END_WORKFLOW.md)建立三件套记录。

## 当前状态

| 项目 | 状态 |
| --- | --- |
| 包骨架、`src/` 布局、`pyproject.toml`、动态版本、MIT 许可 | 已完成 |
| 设计方案确认、软件架构、代码规范、项目规范、AI 流程 | 已完成 |
| ARES 词表占位 `ares/vocabulary.py` | 仅有占位，功能未实现 |
| CLI 入口 | 仅有 `main` 占位；`arestools --version` 尚未可用 |
| 运行报告/数据解析 | 未开始 |
| 配置生成/派生/合并、k 点生成 | 未开始 |
| PyPI 与 TestPyPI 发布通道 | 已打通；`0.1.0` 骨架已发布 |
| 设计待确认项 | OQ-01～OQ-06 已决；OQ-07（Python/CI 矩阵）开放 |

当前没有进行中的开发任务。下一步从 `CLI_BASELINE` 开始。

## 里程碑

### M0：项目基础（已完成，`0.1.0`）

- 包框架、CLI 入口占位、测试骨架。
- 设计确认、软件架构、代码规范、项目规范、AI 开发流程和本地环境。
- 建立 PyPI/TestPyPI 发布通道并发布骨架版本 `0.1.0`。

> `0.1.0` 只用于占位和验证发布流程，不是可用版本。

### M1：核心基础与 `inspect`（建议 `0.2.0`）

目标：命令可运行、ARES 配置可读、能检查一个真实运行目录。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `CLI_BASELINE` | argparse 子命令骨架、`--version`、无参数/TTY 行为、错误层级与退出码映射 | 非 TTY 不等待输入；`--version` 输出包版本和报告 schema；退出码 2–6 可测 |
| `VOCABULARY` | ARES 大写别名、作用域和枚举永久编号的冻结词表；读取归一化和写出转换 | 全大写/数字输入与规范输入等价；别名冲突、越界编号报错；生成文本使用大写别名和数字枚举 |
| `STRUCTURES` | POSCAR 与 ARES 结构格式读取 | 真实结构夹具可读；未知格式/无效坐标明确报错；不修改结构文件 |
| `INSPECT` | 运行上下文、`<prefix>.json` schema 1 解析、产物清单、文本与 `--json` 输出 | 真实 ARES 小算例夹具；报告缺失/schema 不支持时失败；不使用 `.log` |

前置风险：`VOCABULARY` 从 ARES 复制别名/编号表前，需要先确认 ARES 仓库的许可证或表数据的使用授权
（当前 ARES2026 的 `LICENSE` 为空）。

### M2：结果提取与绘图（建议 `0.3.0`）

目标：读取 ARES 科学数据文件，稳定导出 CSV/TSV/JSON，并生成基础图。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `EXTRACT_BANDS` | `.eigen.dat`（schema 1）和 `.bands.dat`（schema 1/2）解析、筛选与导出 | 自旋/带/能量筛选；保留 Ha/eV 双列、1-based 索引；坏行或版本不支持失败 |
| `EXTRACT_DOS` | `.dos.dat`、`.pdos.dat`（schema 1）解析与导出 | 标量/自旋列、PDOS 通道标签、单位 states/eV；不重算 DOS |
| `EXTRACT_OPTICS` | `.optics.dat`（schema 1，13 列）解析与导出 | 六分量实部/虚部、静态零频值；检查单位/张量顺序/归一化声明 |
| `PLOTTING` | matplotlib 能带、DOS/PDOS、光学图 | 默认 `Agg` 保存；高对称点标签来自 `# node`；`--show` 显式；smoke test |

前置：M1 的 `INSPECT` 和真实 ARES 夹具；`EXTRACT_*` 可拆成独立任务。

### M3：配置生成与 k 点（建议 `0.4.0`）

目标：生成、派生和合并不改变源科学参数的 ARES TOML，并生成合法 k 点片段。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `CONFIG_INIT` | 从结构和物种映射生成最小 SCF 配置 | 使用大写别名/数字枚举；显式 `DFT`/`XCBACK`/`NSPIN`；不猜赝势/泛函 |
| `CONFIG_DERIVE` | 从 SCF 派生 `nscf`/`bands`/`dos`/`pdos`/`optics` 固定势配置 | 逐项保持源科学参数；设置 `CALC`/`POTSRC`；不继承源 `[OUT]`；不自动增大 `NBND`；`bands`/`nscf` 缺 k 点报错 |
| `CONFIG_CHECK`、`CONFIG_APPLY` | 配置检查、顶层 section 安全合并 | 备份/原子替换/拒绝覆盖/`--replace`；`[KPTS]` 与 `[kpoints]` 同名识别；不破坏注释和未触及 section |
| `KPOINTS_GENERATE` | `gamma`/`automatic`/`spacing`/`explicit`/手动 `line` 片段 | 数字 `KMODE`；显式权重校验；路径节点合法性；不自动归一化或连接断点 |
| `KPOINTS_AUTO` | 可选 `kpath` extra 的三维 bulk `seekpath` 路径 | 缺少 `seekpath` 退出 6；1D/2D 不自动生成；标准化/超胞/断段警告可见 |

前置：`VOCABULARY`、`STRUCTURES`；`CONFIG_DERIVE` 依赖 `CONFIG_INIT` 的配置模型（可只依赖读取层）。

### M4：硬化、CI 与发布（建议 `0.5.0` → `1.0.0` 候选）

- `CI_MATRIX`：解决 OQ-07，确定支持的 Python 版本，建立最小 CI 矩阵；覆盖基础安装和
  `kpath` extra。
- 兼容性工作：补齐 ARES 报告/数据 schema 版本处理和真实夹具；错误路径、非 TTY、stdout
  纯净性和打包安装测试。
- 文档与维护：用户指南、发布说明、版本兼容范围和可选的 Trusted Publishing 流程。
- 完成设计第 11 节阶段 1 的验收后，再评估是否发布 `1.0.0`；阶段 2 的更多模板、筛选参数、
  1D/2D 路径辅助按需求另行排期。

## 任务依赖

```text
CLI_BASELINE ─> INSPECT ─> EXTRACT_* ─> PLOTTING
VOCABULARY ──> INSPECT, CONFIG_*, KPOINTS_*
STRUCTURES ──> CONFIG_INIT, KPOINTS_*
KPOINTS_GENERATE ─> KPOINTS_AUTO
CI_MATRIX / 兼容性 / 发布 ─> 1.0.0 候选
```

## 发布节奏

1. 每个里程碑先完成三件套任务记录和验收测试，再更新 `__version__`。
2. 先构建并上传 `testpypi`，用下面的命令验证；确认无误后发布正式 PyPI。

   ```bash
   python -m pip install \
     --index-url https://test.pypi.org/simple/ \
     --extra-index-url https://pypi.org/simple ares-tools
   ```

3. 上传前运行 `python -m pytest`、`ruff check .`、`ruff format --check .`、
   `python -m build`、`twine check dist/*`。
4. 已发布版本不覆盖；每个版本只做一次正式发布。

## 当前风险与决策门

| 项 | 影响 | 处理 |
| --- | --- | --- |
| ARES 别名/编号表的使用授权 | `VOCABULARY` 是否能直接复制表 | 在开始 `VOCABULARY` 前确认 ARES 许可证/授权，或改为可独立验证的公开事实表 |
| 真实 ARES 输出夹具 | `INSPECT`/`EXTRACT_*` 的 schema 验收 | 先建立小型真实算例夹具并记录版本、输入、单位和校验和 |
| OQ-07 Python/CI | 语法兼容和发布验证范围 | 在 M1 结束前确定 CI 矩阵并关闭 OQ-07 |
| GitHub 推送/Trusted Publishing | CI 和发布自动化 | 先确认 GitHub 推送可用；本地 twine 发布不依赖 GitHub |
| `0.1.0` 为骨架版本 | 用户可能误用 | README/发布说明保持“框架阶段”说明，首个功能版本后再提升可用性 |

## 第一版非目标（本路线图不排期）

运行 ARES/DFT、作业提交、WFC/aresbin/PAO/PAW 增广、EBS、跃迁偶极、CIF/更多结构格式、
1D/2D 自动路径、磁空间群路径、完整 ARES 科学校验。
