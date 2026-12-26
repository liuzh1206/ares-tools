# T29-TOML_RENDERING 开放问题

## T29-OQ-01：多行格式的范围

- 决定：任何包含子数组的列表多行输出；内层数组保持单行；标量数组保持单行。
- 理由：双层数组是主要可读性问题，全部展开会让 `KWKPATH`、`KPOINTS` 等过长。

## T29-OQ-02：注释覆盖范围

- 决定：补 `[OPT]` 和派生输入中出现的基础字段；不承诺覆盖所有 ARES 字段。
- 理由：注释表是人工维护的，字段语义需要可靠来源；本次优先修复光学输入和常见派生字段。

## T29-OQ-03：纯 Python 渲染是否带注释

- 决定：`render_toml` 保持纯 TOML；`AresInput.render`、`EpcInput.render` 和直接写输入的 API
  默认带字段注释，传 `comments=False` 时输出纯 TOML。
- 理由：API 生成的文件默认可读，同时保留已有纯 TOML 接口和无注释输出能力。
