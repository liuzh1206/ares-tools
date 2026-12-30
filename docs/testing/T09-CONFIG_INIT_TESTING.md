# T09-CONFIG_INIT 测试矩阵

- 当前阶段：已完成（R2）
- 设计：[T09-CONFIG_INIT 设计](../architecture/T09_CONFIG_INIT.md)
- 状态：[T09-CONFIG_INIT 状态](../implementation-notes/T09-CONFIG_INIT_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| CFI-A1 | CLI/必需参数 | `--task`、`--kpoints` 必填；`--structure`、`--species`、`--pseudo-dir` 可选；重复映射和格式错误明确失败 | `tests/test_config_init.py`、`tests/test_config_init_cli.py` 参数/必填用例 | Passed |
| CFI-A2 | 结构/物种/路径 | 结构可读、标签一一对应、默认 `<LABEL>.upf` 映射；`STRUCT`/`PPDIR` 相对输出 TOML，PSEUDO 相对 PPDIR | `test_species_mapping_validation`、`test_relative_paths_from_output_config` | Passed |
| CFI-A3 | 任务/前缀/输出目录 | `CALC` 映射 scf=0/relax=5/vc-relax=6/md=7；默认/覆盖 `PREFIX`、`OUTDIR`；`md` 警告 | `test_build_task_codes`、`test_default_prefix_skips_zero_count_and_allows_override`、`test_md_prints_warning_and_writes_template` | Passed |
| CFI-A4 | 自旋/SOC/磁化 | `--nspin 1|2|4`、`--lspinorb`、`--starting-magnetization`、`--spin-angle`；条件校验和写入 `NSPIN/MAG/ANGLE1/ANGLE2/LSPINORB` | `test_spin_2_magnetization`、`test_spin_4_soc_and_angles`、`test_spin_validation` | Passed |
| CFI-A5 | XC/hybrid | `--input-dft` 名称/编号/数字对、`--xc-backend`；输出 `DFT/XCBACK` 按数字/名称规则；hybrid 写 `SYMMET/SYMM=false`；非 hybrid 写 `SYMM=true`；不生成 `[ADV.EXX]` | `test_xc_mapping`、`test_xc_validation`、`test_hybrid_adds_disabled_symmetry`、`test_semilocal_xc_keeps_enabled_symmetry` | Passed |
| CFI-A6 | vdW | 默认不写 `VDWCORR`；接受 `none`（不写）和 D3/D3M recipe（2..9）；不支持 D2；不生成旧 `VDW` | `test_vdw_mapping`、`test_vdw_defaults_to_none_and_rejects_d2` | Passed |
| CFI-A7 | DFT+U/V | 物种/原子级 Hubbard、`U/J`、`DFTUON/FORM/UTPROJ/VPAIRS`；U/J/原子/物种校验；V file 不解析科学内容 | `test_dftu_species_atom_vpairs_and_options`、`test_dftu_validation`、`test_dftu_vpairs_requires_hubbard_and_readable_file` | Passed |
| CFI-A8 | 输出安全 | 默认 `<task>.toml`（T30 后）、`--force`、原子写入、不覆盖源结构、失败无半成品 | `test_write_section_order_and_parseable_output`、`test_write_output_safety`、`test_write_refuses_to_overwrite_vpairs`、`tests/test_fs.py` | Passed |
| CFI-A9 | 质量门/ARES | 完整测试、ruff、文档；生成配置可被 ARES 解析/准备检查（能提供时） | 下方执行证据 | Passed |
| CFI-A10 | 基础模板默认值 | SCF/relax/vc-relax/md 写基础 `SYS`（ECUT/ERHO/NBND/OCC/SMEAR/DEGAUSS）、`SYMMET`、`ELEC`、`ION`/`LATT`、任务 `OUT`；SCF/relax/vc-relax 写 `FORCES`/`STRESS=true`；vdW 默认不写；生成配置通过本地检查 | `test_build_task_codes`、`test_vdw_mapping`、`test_vdw_defaults_to_none_and_rejects_d2`、`test_generated_init_passes_local_config_check` | Passed |
| CFI-A11 | 赝势默认 | 省略 `--species` 时生成 `<LABEL>.upf`；省略 `--pseudo-dir` 时 `PPDIR = "."`；显式参数可覆盖 | `test_species_default_to_label_upf_and_pseudo_dir_default_dot`、`test_init_accepts_default_species_and_pseudo_dir` | Passed |
| CFI-A12 | 结构解析 | 省略 `--structure` 默认 `ares.cell`；显式 `--outdir` 从 `<prefix>.final.cell`/`final.cell` 取结构；多候选消歧 | `test_resolve_init_structure_defaults_to_current_ares_cell`、`test_resolve_init_structure_uses_outdir_final_cell`、`test_resolve_init_structure_requires_final_cell_in_outdir`、`test_resolve_init_structure_requires_unique_or_prefixed_final_cell`、两个 CLI 用例 | Passed |
| CFI-A13 | k 点必填 | `--kpoints` 缺失报用法错误；支持片段文件或直接模式；拒绝覆盖片段文件 | `test_config_init_requires_task_and_kpoints`、`test_build_uses_supplied_kpoints`、`test_write_refuses_to_overwrite_kpoints` | Passed |
| CFI-A16 | 直接 k 点模式 | `--kpoints automatic --grid ...` 直接生成 `[KPTS]`；文件模式与直接参数互斥 | `test_init_accepts_direct_kpoints_mode`、`test_init_direct_kpoints_options_require_mode` | Passed |
| CFI-A14 | 模板注释 | 基础字段和已启用的可选字段带英文注释；注释集中维护；短行 `#` 对齐 | `test_init_comments_describe_defaults_and_align`、`test_init_comments_cover_optional_fields` | Passed |
| CFI-A15 | k 点错误提示 | `--kpoints` 文件不存在时报错列出全部 k 点模式和直接写法 | `test_config_init_missing_kpoints_file_lists_modes` | Passed |

## 夹具与验证记录

- 复用 T03 的 `tests/fixtures/structures/valid/selective_dynamics.cell` 和临时 cell；
  配置生成测试使用临时目录；不写回源结构；k 点片段测试使用 `tests/fixtures/kpoints/gamma.toml`。
- 真实 ARES 输入检查使用生成的 `ares.toml` 和含 `NSPIN=4`、SOC、hybrid/DFT+U、
  D3-BJ 的配置，执行 `ares dump-input <input.toml>`，两次均退出 0。
- 仅验证 ARES 输入解析/规范化；未运行完整 SCF，不将 ARES 加入默认测试依赖。
- 生成配置的 `STRUCT`/`PPDIR` 相对输出 TOML，`PSEUDO` 相对 `PPDIR`；真实检查所用结构为
  T03 的 `selective_dynamics.cell`，pseudo 目录使用占位 `pot`。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_config_init.py tests/test_config_init_cli.py -q`：
  `106 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`1151 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`304 files already formatted`。
- 真实 ARES `dump-input`：最小配置和含 hybrid/DFT+U/D3-BJ 的配置均通过。
