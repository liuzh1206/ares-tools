# T30-CONFIG_INIT_OUTPUT 开放问题

## T30-OQ-01：默认文件是否跟随任务名

- 决定：是。`scf.toml`、`relax.toml`、`vc-relax.toml`、`md.toml`。
- 理由：与 `nscf` 的 `<task>.toml` 默认和输入派生优先查找的 `scf.toml` 一致。

## T30-OQ-02：是否同时改 `config check`/`inspect` 的默认文件

- 决定：不改。
- 理由：两者是通用运行/检查入口，默认 `ares.toml` 是既有契约；本次只修 SCF 输入生成物。
