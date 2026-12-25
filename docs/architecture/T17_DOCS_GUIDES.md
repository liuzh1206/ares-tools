# T17-DOCS_GUIDES 设计

- 状态：已完成（R2）
- 任务：`T17-DOCS_GUIDES`
- 依据：[任务拆分](TASKS.md)、[总体设计](ARES_TOOLS_DESIGN.md)、
  [项目规范](../guides/PROJECT_STANDARDS.md)
- 范围：用户使用指南、发布/兼容说明、文档索引
- 非目标：新功能、版本号提升、实际发布或 `T18-RELEASE_AUTOMATION`

## 1. 用户指南

新增 `docs/guides/USAGE.md`，面向最终用户覆盖：

- 安装基础包和开发环境；Python 最低 3.11，ASE 与 matplotlib 是基础依赖；
- 核心命令：`inspect`、`bands extract/plot`、`dos extract/plot`、
  `config init/derive/check/apply`、`kpoints generate`；
- 输入/输出示例：ARES TOML、报告/结果文件、CSV/TSV/JSON 片段和 k 点片段；
- 常用边界：不运行 ARES、不解析 `.log`、不猜文件名/科学参数，配置写入备份与原子替换，
  非 TTY 不等待；
- 未实现范围：光学提取/绘图按用户要求暂缓，Wannier 不在范围；PAO 输入生成由 T23/T24
  支持；`1.0.0` 尚未决定。

## 2. 发布与兼容

新增 `docs/guides/RELEASE_AND_COMPATIBILITY.md`，包含：

- 当前版本 `0.1.0` 是骨架版本；功能里程碑版本仍由后续发布任务决定；本任务不改版本号。
- 支持的 Python：3.11/3.12/3.13；运行依赖：numpy、toml、ASE、matplotlib。
- ARES 输入/输出兼容范围：
  - TOML：接受大写和规范小写名称、枚举词或数字；生成使用大写名称和数字枚举；
  - 报告：`<prefix>.json` schema 1；
  - eigen：schema 1；bands：schema 1/2；DOS/PDOS：schema 1；
  - optics：T07 用户跳过，当前不提供解析/导出兼容承诺。
- 变更和弃用规则：
  - 不支持的数据格式/schema 明确失败，不静默降级；
  - 破坏性接口变化需设计/开放问题记录和迁移说明；
  - 数据列、单位、schema 和 CLI 退出码属于公开契约。
- 发布流程占位：版本提升、构建、TestPyPI/PyPI 安装验证由 T18/T19 执行；本任务不发布。

## 3. 文档索引

- `docs/README.md` 增加使用指南、兼容说明入口；
- 根 `README.md` 增加“下一步”链接和简明命令示例；
- 链接检查覆盖新增文档；
- 不新增重复的任务记录或自动生成文档。

## 4. 验收

- 用户能按 README/使用指南完成安装、输入生成、配置、提取和 k 点生成；
- 兼容/弃用规则和跳过范围有明确说明；
- 文档索引与链接检查通过；
- 不改变生产代码，不发布，不 push。
