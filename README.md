# ares-tools

ARES 的 Python 输入输出与配置工具：输入生成、配置生成/修改、结果解析、数据导出和可选的
matplotlib 绘图。

当前状态：**M3 实现阶段**，CLI 基线、ARES 输入词表、`ares.cell` 结构读取、运行报告检查
（`inspect`）、能带/本征值提取（`bands extract`）、DOS/PDOS 提取（`dos extract`）、
能带/DOS 绘图（`bands plot`/`dos plot`）、初始配置生成（`config init`）、配置派生
（`config derive`）、本地配置检查（`config check`）和配置片段合并（`config apply`）已实现；
光学提取和光学绘图按用户要求暂缓，k 点生成尚未实现。总体设计已确认，
软件架构见
[docs/architecture/SOFTWARE_ARCHITECTURE.md](docs/architecture/SOFTWARE_ARCHITECTURE.md)；
源码架构见 [docs/architecture/SOURCE_ARCHITECTURE.md](docs/architecture/SOURCE_ARCHITECTURE.md)；
路线图见 [docs/architecture/ROADMAP.md](docs/architecture/ROADMAP.md)；设计文档、代码规范、项目规范和开发流程入口见
[docs/README.md](docs/README.md)。

## 名称

| 项 | 名称 |
| --- | --- |
| PyPI 分发名 | `ares-tools` |
| Python 导入名 | `ares_tools` |
| 命令行 | `arestools` |

## 安装（开发）

```bash
python -m pip install -e ".[dev]"
# 需要绘图时
python -m pip install -e ".[dev,plot]"
# 需要自动 3D 高对称 line 路径时
python -m pip install -e ".[dev,kpath]"
```

`matplotlib` 是 `plot` extra 的可选依赖；未安装时绘图命令会报错并提示
`python -m pip install "ares-tools[plot]"`，输入生成、配置、提取和导出功能不受影响。

开发环境、模块边界和验证命令见 [DEVELOPMENT.md](DEVELOPMENT.md)。

## 命令

当前已实现 `inspect`、`bands extract`、`bands plot`、`dos extract`、`dos plot`、
`config init`、`config derive`、`config check` 和 `config apply`；光学命令按用户要求暂缓，
其余命令为后续计划。

`config derive` 默认从当前目录的 `scf.toml`（否则 `ares.toml`）读取，默认输出
`<task>.toml`；固定势任务要求源配置是 SCF。

```text
arestools inspect --dir RUN [--config FILE] [--prefix P] [--outdir DIR] [--json]

arestools bands extract  --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--file FILE] [--spin all|up|down]
                         [--band-range MIN MAX]
                         [--energy-window MIN MAX --energy-unit ha|ev]
                         [--format csv|tsv|json] [-o FILE] [--force]
arestools bands plot     --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [-o IMAGE] [--force] [--show]
arestools dos extract    --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--file FILE] [--kind total|pdos]
                         [--spin all|up|down] [--format csv|tsv|json] [-o FILE] [--force]
arestools dos plot       --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--kind total|pdos]
                         [--energy-window MIN MAX --energy-unit ha|ev]
                         [-o IMAGE] [--force] [--show]
arestools optics extract --dir RUN ... [--format csv|tsv|json] [-o FILE]
arestools optics plot    --dir RUN ... [-o IMAGE] [--show]

arestools kpoints generate --mode gamma|automatic|spacing|explicit|line ...

arestools config init   --task scf|relax|vc-relax|md
                        --structure FILE --species LABEL:PSEUDO ... --pseudo-dir DIR
                        [--nspin 1|2|4] [--lspinorb]
                        [--starting-magnetization LABEL:VALUE ...]
                        [--spin-angle LABEL:ANGLE1:ANGLE2 ...]
                        [--input-dft VALUE] [--xc-backend builtin|libxc]
                        [--vdw-correction RECIPE]
                        [--hubbard SPECIES:ORBITAL:U[:J] ...]
                        [--hubbard-atom ATOM:ORBITAL:U[:J] ...]
                        [--dftu-formulation FORM] [--dftu-projector PROJECTOR]
                        [--v-pairs FILE] [--ecut VALUE] [--erho VALUE]
                        [--fft-grid N1 N2 N3] [--prefix P] [--outdir DIR]
                        [-o FILE] [--force]
arestools config derive [--from SOURCE_TOML]
                        --task scf|relax|vc-relax|md|nscf|bands|dos|pdos|optics
                        [--structure FILE] [--species LABEL:PSEUDO ...]
                        [--pseudo-dir DIR] [--input-dft VALUE]
                        [--xc-backend builtin|libxc] [--nspin 1|2|4]
                        [--ecut VALUE] [--erho VALUE] [--fft-grid N1 N2 N3]
                        [--kpoints FILE] [--nbnd N] [--optics-file FILE]
                        [-o FILE] [--force]
arestools config apply  --target ares.toml --fragment FILE [--replace] [--dry-run]
arestools config check  ares.toml [--json]
```

完整参数与行为约定以设计文档为准。

## 目录结构

```text
ares-tools/
  .github/workflows/          # CI 与发布工作流（待配置）
  docs/
    README.md
    AI_END_TO_END_WORKFLOW.md
    architecture/ARES_TOOLS_DESIGN.md
    architecture/SOFTWARE_ARCHITECTURE.md
    architecture/SOURCE_ARCHITECTURE.md
    architecture/ROADMAP.md
    architecture/TASKS.md
    guides/CODING_STANDARDS.md
    guides/PROJECT_STANDARDS.md
    implementation-notes/
    open-questions/DESIGN_OPEN_QUESTIONS.md
    testing/
  src/ares_tools/
    __init__.py
    __main__.py
    cli/
      __init__.py
      main.py
      menu.py
    core/
      __init__.py
      errors.py
      fs.py
      schemas.py
      export.py
    ares/
      __init__.py
      vocabulary.py
      structures.py
      config.py
      kpoints.py
      artifacts.py
    results/
      __init__.py
      _common.py
      bands.py
      dos.py
      optics.py
    plotting/
      __init__.py
      _common.py
      bands.py
      dos.py
      optics.py
  tests/
    fixtures/
      README.md
      ares_runs/              # 真实 ARES 小型输出
      structures/             # ares.cell 结构
    test_package.py
  tools/                      # 开发/维护脚本（不打包）
    README.md
  AGENTS.md
  DEVELOPMENT.md
  LICENSE
  pyproject.toml
  README.md
```

模块职责与边界见软件架构，源码分层、依赖方向和新增功能放置规则见
[源码架构](docs/architecture/SOURCE_ARCHITECTURE.md)。任务记录命名和目录约定见
[docs/README.md](docs/README.md)。

## 许可证

本项目使用 [MIT License](LICENSE)。
