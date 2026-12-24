# ares-tools

ARES 的 Python 输入输出与配置工具：输入生成、配置生成/修改、结果解析、数据导出和 matplotlib 绘图。

当前状态：**项目框架阶段**，各模块只有占位，尚未实现功能。设计文档见
[docs/architecture/ARES_TOOLS_DESIGN.md](docs/architecture/ARES_TOOLS_DESIGN.md)，开发流程与文档入口见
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
# 需要自动 3D 高对称 line 路径时
python -m pip install -e ".[dev,kpath]"
```

开发环境、模块边界和验证命令见 [DEVELOPMENT.md](DEVELOPMENT.md)。

## 计划中的命令

```text
arestools inspect --dir RUN [--json]

arestools bands extract  --dir RUN ... [--format csv|tsv|json] [-o FILE]
arestools bands plot     --dir RUN ... [-o IMAGE] [--show]
arestools dos extract    --dir RUN ... [--format csv|tsv|json] [-o FILE]
arestools dos plot       --dir RUN ... [-o IMAGE] [--show]
arestools optics extract --dir RUN ... [--format csv|tsv|json] [-o FILE]
arestools optics plot    --dir RUN ... [-o IMAGE] [--show]

arestools kpoints generate --mode gamma|automatic|spacing|explicit|line ...

arestools config init   --task scf ...
arestools config derive --from SCF_TOML --task nscf|bands|dos|pdos|optics ...
arestools config apply  --target ares.toml --fragment FILE [--replace] [--dry-run]
arestools config check  ares.toml [--json]
```

完整参数与行为约定以设计文档为准。

## 目录结构

```text
ares-tools/
  AGENTS.md
  DEVELOPMENT.md
  pyproject.toml
  README.md
  docs/
    README.md
    AI_END_TO_END_WORKFLOW.md
    architecture/ARES_TOOLS_DESIGN.md
    guides/
    implementation-notes/
    open-questions/DESIGN_OPEN_QUESTIONS.md
    testing/
  src/ares_tools/
    __init__.py
    cli.py
    errors.py
    config.py
    kpoints.py
    structures.py
    artifacts.py
    bands.py
    dos.py
    optics.py
    plotting.py
    schemas.py
  tests/
    fixtures/
    test_package.py
```

模块职责与边界见设计文档第 3 节。任务记录命名和目录约定见
[docs/README.md](docs/README.md)。
