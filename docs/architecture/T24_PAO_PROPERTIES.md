# T24-PAO_PROPERTIES 设计

- 状态：已完成（R2）
- 任务：`T24-PAO_PROPERTIES`
- 依据：[任务拆分](TASKS.md)、[T23-PAO_PROJECTION](T23_PAO_PROJECTION.md)、
  ARES2026 `762b363c3`（2026-12-24）的 PAO 输入实现与 `docs/guides/PAO.md`
- 范围：从已有 PAO 模型输入生成 PAO 性质计算输入，并生成独立 `ares-pao`
  文件模式输入
- 非目标：SCF/NSCF 到 PAO 模型的投影与 ACBN0/EACBN0 迭代（T23）、运行 ARES 或
  `ares-pao`、解析或绘图 PAO 结果；ARES 原生 optics 属于 T22，不能与 PAO optics 混用

## 1. 目标

主程序的 PAO 模型输入已经由 T23 生成。T24 处理后续消费阶段：

1. 以现有 PAO 模型输入为来源，保留其结构、赝势、控制、k 点和输出约束，增加或修改
   PAO 性质计算字段。
2. 生成主程序 `ares` 的 PAO 性质输入（`pao_mode = "run"`）。
3. 生成只读已发布 PAO 模型的独立 `ares-pao` 文件模式输入（`pao_mode = "files"`），
   不重新投影、不运行 SCF/NSCF。

## 2. CLI 与菜单入口

新增独立顶级命令：

```text
arestools pao run  --from MODEL.toml [--pao-file PROPS.toml] ... [-o pao_properties.toml]
arestools pao files --from MODEL.toml [--pao-file PROPS.toml] ... [-o replay.toml]
```

两者都与 T23 的 `config derive --task pao` 分开，不调用 SCF/NSCF 投影逻辑。
T23 的 `config derive --task pao`/`--attach-pao` 同时新增 `--pao-file`，用于在当前
模型创建阶段补入 ARES2026 新增字段；该片段不能切换到文件模式。

- `--from`：已有 PAO 模型输入，必须满足 `control.calculation = pao` 且
  `[pao].pao_mode = "run"`；缺失时报错。
- `--pao-file`：可选，含恰好一个 `[PAO]` 或 `[pao]` section 的 TOML 文件。可使用
  ARES2026 当前全部 `[pao]` 键；大写和小写名称、布尔词和数字枚举按统一词表规范化。
- 常用性质开关可直接使用 `--pao-hk`、`--pao-z2pack`、`--pao-bands`、`--pao-dos`、
  `--pao-optics`、`--pao-transport`、`--pao-topology`、`--pao-band-occ`、
  `--pao-effective-mass`、`--pao-density`、`--pao-ipr`、`--pao-kappa`、`--pao-hall`、
  `--pao-mobility`、`--pao-emissivity`、`--pao-conductivity`。
- `-o/--output`：默认分别为 `pao_properties.toml` 和 `replay.toml`；覆盖已有文件需要
  `--force`。
- 合并优先级：来源 `[pao]` < `--pao-file` < 直接性质开关。`--pao-mode` 由子命令决定，
  片段中冲突的模式直接拒绝。

菜单新增独立顶层入口，两个状态化表单分别对应 `pao run` 和 `pao files`；表单保留来源、
片段、输出和覆盖设置，并打印等价命令。菜单表单通过 `--pao-file` 设置高级性质字段。

## 3. 字段与模式约束

`ares/vocabulary.py` 补齐 ARES2026 当前 `[pao]` 字段、大小写别名、布尔路径和整数枚举表；
生成 TOML 仍使用大写名称、数字枚举和 `true`/`false`。

`pao run`：

- 保留模型来源的投影/组装字段，`pao_mode` 固定为 `run`。
- 最终输入至少包含一个 PAO 性质/后处理任务。
- 请求性质任务时要求 `pao_interp = true`，不自动修改用户的投影设置。

`pao files`：

- 只读取已发布的 PAO 模型；输出中移除投影/组装字段（`pao_basis`、`pao_threshold`、
  `pao_shift`、`pao_nspinor`、`pao_basispath`、`pao_basis_preset`、`pao_basis_shells`、
  `pao_pseudo_orbitals`、`pao_shift_eta_ev`）以及 ACBN0/eACBN0、restart、
  Hubbard-card 和 sparse 字段。
- `--pao-file` 若显式包含上述组装/run-only 字段则拒绝并说明文件模式不能重新投影；
  来源模型中的这些字段随模式转换自动移除。
- 最终输入必须至少包含一个性质/后处理任务；`pao_mode` 固定为 `files`。
- 不修改来源的 `control.calculation`（仍为 `pao`），不创建 SCF/NSCF 任务。

仅支持未迁移模型的来源不在这里猜测：`--from` 缺失 PAO 模型特征、文件模式无任务、
片段中出现组装字段、直接开关与片段模式冲突都必须给出可操作的错误。

## 4. 路径与写入

- 来源 `[pao]` 和片段的相对文件路径以各自文件所在目录为基准，写回时转换为相对输出文件
  目录的路径。
- `pao_output` 是模型输出子目录，不作为输入路径重定位。
- 输出采用现有配置原子写入、拒绝静默覆盖和 `--force` 语义。

## 5. 测试与验收

- 词表：ARES2026 全部 PAO 字段别名、布尔路径、整数枚举和未知键行为。
- `pao run`：保留模型组装字段、直接开关、片段合并、缺模型/无任务/缺 `pao_interp` 报错。
- `pao files`：强制文件模式、移除组装/run-only 字段、拒绝片段中的组装字段、至少一个
  后处理任务、不产生 SCF/NSCF 任务。
- 单独入口：`pao run`、`pao files` 与 T23 `config derive --task pao` 输入隔离。
- 菜单：两个状态化表单、等价 argv、失败保留设置和输出默认值。
- 全量 pytest、ruff check、ruff format --check。
