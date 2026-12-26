# T29-TOML_RENDERING 设计

- 状态：已完成（R1）
- 任务：`T29-TOML_RENDERING`
- 依据：[配置初始化](T09_CONFIG_INIT.md)、[光学输入](T22_OPTICS_INPUT.md)、
  [k 点生成](T13_KPOINTS_GENERATE.md)
- 依赖：`T09-CONFIG_INIT`、`T13-KPOINTS_GENERATE`、`T22-OPTICS_INPUT`

## 1. 背景

当前生成 TOML 时，k 点路径、显式点列、生成矩阵等双层数组都写在一行，阅读困难。
`config init` 的字段注释表也没有覆盖 `[OPT]` 和派生输入中出现的部分基础字段；`nscf`
派生输入直接使用纯 TOML 渲染，完全没有行尾注释。

## 2. 规则

- 任何包含子数组的列表都写成多行：外层列表逐项换行，内层数组保持单行；标量数组保持
  单行。
- `config init`、`nscf` 派生配置和 `kpoints generate` 片段使用同一套 TOML 渲染器。
- 生成配置继续使用集中维护的字段注释表；补上光学字段和派生输入中常见的基础字段。
- `config init`、`nscf` 派生输出、`AresInput` 和直接写输入的 API 默认使用字段注释渲染；
  `comments=False` 可关闭注释；`render_toml` 保持纯 TOML。
- 注释只在字段存在时写出，长度超过对齐列时保留一个空格再写 `#`。
- 生成文件改变的是排版，不改变 TOML 值、单位、顺序或解析结果。

## 3. 非目标

- 不补全所有 ARES 字段的注释；注释表仍按已登记字段维护。
- 不改变 `config apply` 的文本保留策略。
- 不改 ARES 字段、默认值或完整校验。

## 4. 验收

- `kpoints generate` 的双层数组输出多行，内层数组保持可读的单行。
- `nscf --task optics` 的 `[OPT]` 三个字段有英文行尾注释。
- `config init` 仍保留对齐注释和数组可解析性。
- 新的共享渲染器被配置和 k 点模块共同使用。
- 全量测试和 Ruff 检查通过。
