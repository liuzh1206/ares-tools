# T16-SCHEMA_HARDENING 设计

- 状态：已完成（R2）
- 任务：`T16-SCHEMA_HARDENING`
- 依据：[任务拆分](TASKS.md)、[总体设计](ARES_TOOLS_DESIGN.md)第 10 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)
- 范围：解析器夹具与负例审计、打包安装验证、测试证据同步
- 非目标：恢复用户已跳过的 `T07-EXTRACT_OPTICS`，新增 ARES 科学格式，或调用 ARES

## 1. 夹具与负例审计

- 已有真实夹具覆盖：
  - 报告/产物：`scf_si_gamma/`、`bands_si_gamma/`、`bands_o2_spin/`；
  - eigen/bands：`bands_si_gamma/`、`bands_o2_spin/`；
  - DOS/PDOS：`pdos_si_gamma/`、`pdos_o2_spin/`。
- 夹具 README 已记录来源、输入、单位和 SHA-256；T16 复核这些记录，不重复生成或改写科学数据。
- `optics` 解析器与夹具不进入本任务：`T07-EXTRACT_OPTICS` 已被用户跳过，`results/optics.py`
  不是已实现解析器；不得用合成 optics 数据伪造正例。
- 现有负例测试覆盖缺字段/缺列、坏行/错误列数、不支持 schema、未知格式和
  `unavailable` 缺失值；T16 复核并记录到测试矩阵。若审计发现缺口，只增加缺少的负例，不改变
  已确认的字段契约。

## 2. 打包与安装验证

- 将 `build`、`twine` 加入开发依赖，使构建/发布检查可复现；不进入运行时依赖。
- 构建 `ares_tools-<version>.tar.gz` 和 wheel，运行 `twine check`。
- 在临时干净虚拟环境中分别安装 wheel 和 sdist，检查：
  - 导入 `ares_tools`；
  - `arestools --version` 入口点；
  - 基础运行依赖（ASE、matplotlib、numpy、toml）可解析。
- 不运行 `twine upload`，不修改版本号，不提交 `dist/`。

## 3. 元数据测试

- 增加轻量测试：已安装元数据中的运行时依赖包含 ASE 和 matplotlib，且没有 `plot`/`kpath`
  extra；`Requires-Python` 与当前 `pyproject.toml` 一致；console script `arestools` 存在。
- 不把完整构建/安装放进日常 pytest；构建和干净安装证据由任务记录和后续 CI/发布任务复用。

## 4. 文档

- 更新测试矩阵、夹具 README 索引和开发依赖说明。
- 明确 optics 范围跳过、无未记录成功路径。

## 5. 验收

- 每个已实现解析器都有正例与负例证据；`optics` 的跳过状态有明确记录；
- wheel/sdist 构建、`twine check` 和干净安装成功；
- 全量测试、lint 和文档链接通过；
- 不伪造真实 ARES 数据，不发布或 push。
