# T05-EXTRACT_BANDS 测试矩阵

- 当前阶段：已完成（R2）
- 设计：[T05-EXTRACT_BANDS 设计](../architecture/T05_EXTRACT_BANDS.md)
- 状态：[T05-EXTRACT_BANDS 状态](../implementation-notes/T05-EXTRACT_BANDS_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| BND-A1 | 线路径配置兼容 | 配置读取接受 `[kpoints] path` 的标签/数值混合数组，其他 TOML 规则不变 | `test_load_accepts_ares_mixed_type_line_path`、`test_load_still_rejects_an_invalid_array_after_mixed_type_fallback` | Passed |
| BND-A2 | Eigen 读取 | 真实标量 eigen、费米/计算元数据、数值权重/占据正确；保留 1-based 索引 | `test_read_real_scf_eigen` | Passed |
| BND-A3 | Eigen 缺失值 | 真实 bands eigen 的 `unavailable` 权重/占据映射为缺失，必需数值不宽容 | `test_read_real_bands_eigen_unavailable_optional_fields`、`test_invalid_eigen_files` | Passed |
| BND-A4 | Bands 标量 | 真实 schema 1 bands、`# node`、`path_coordinate`、费米和隐式 spin 1 正确 | `test_read_real_bands_schema_1` | Passed |
| BND-A5 | Bands 自旋 | 真实 schema 2 bands 的 spin 1/2、费米和节点正确 | `test_read_real_bands_schema_2_spin` | Passed |
| BND-A6 | 格式错误 | 不支持 schema、错列头、坏行、非有限必需值、缺必需字段明确失败且不部分输出 | `test_invalid_eigen_files`、`test_invalid_band_files`、`test_read_unknown_format` | Passed |
| BND-A7 | 筛选 | 自旋、带范围、能量窗口（Ha/eV）、组合筛选正确；无效筛选/空结果报错 | `test_filter_spin_band_and_energy_window`、`test_filter_band_range_and_energy_units`、`test_filter_invalid_arguments` | Passed |
| BND-A8 | Dataset/export | 列、单位、metadata、kind、schema、CSV/TSV/JSON 结构和原始精度正确 | `test_to_dataset_*`、`tests/test_export.py` 6 项 | Passed |
| BND-A9 | 输入选择/CLI | 默认 bands/eigen 优先级、`--file` 覆盖、`--format`/`-o`/`--force` 正确 | `tests/test_bands_cli.py` 中默认选择、显式文件、输出格式用例 | Passed |
| BND-A10 | 验证边界 | 非 TTY 不等待；stdout 无诊断；缺失/坏文件/参数/写冲突退出码正确 | `test_subprocess_non_tty_does_not_wait`、错误退出码用例 | Passed |
| BND-A11 | 输出安全 | 文件写入原子；不覆盖已有文件除非 `--force`；不覆盖源输入产物 | `tests/test_fs.py`、`test_output_file_and_overwrite_rules`、`test_refuses_to_overwrite_the_selected_input_artifact` | Passed |
| BND-A12 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | 下方执行证据 | Passed |

## 夹具计划

- `scf_si_gamma/`（T04）：真实标量 eigen，数值 k 权重/占据。
- `bands_si_gamma/`：真实 Si line-path bands schema 1 和对应 eigen（权重/占据
  `unavailable`）。
- `bands_o2_spin/`：真实共线自旋 bands schema 2 和对应 eigen。
- 真实夹具包含输入、报告和 `.bands.dat`/`.eigen.dat`；不提交日志、投影、WFC、二进制状态、
  结构和赝势输入。报告中的机器相关绝对路径改为相对路径。
- 夹具来源、输入/输出和校验和见下节和夹具目录 README。

## 夹具实际记录

- `scf_si_gamma/`：T04 的真实 Si SCF 输出；其中 eigen 有数值 k 权重/占据。校验和见
  `scf_si_gamma/README.md`。
- `bands_si_gamma/`：真实 Si line-path bands schema 1 及对应 eigen（权重/占据
  `unavailable`）；`ares.toml` 使用混合类型 path 数组。校验和：

```text
ares.toml        d34214fdb8889fc5d51c34f62ef9f75a4d8bdf48ed289423552e9beec5014974
ares.json        29a2a5c5f973b8d779dbb2d4d51ed619657658c73ef59aa9d2bc426936a43441
ares.bands.dat   803474549a66693f7ce7a3135df5b6ddab53e505708e184c8f794ee037888a39
ares.eigen.dat   0b691dbdf4d33a2767bd2736bac9725126912dc1f00b187dbcbb3528b72fde13
```

- `bands_o2_spin/`：真实 O2 共线自旋 line-path bands schema 2 及对应 eigen；`ares.toml`
  使用混合类型 path 数组。校验和：

```text
ares.toml        97cc9f7562a2d3ef5de2482316ec662091d2751787e44d017204d45af1f7a4a1
ares.json        2d123e7069426df52e031be07a16f47a74f61b30167910f896ffed3c57030c26
ares.bands.dat   19141c8fd2631fc621f5f04747ae77f8b6a3d0c22abd32a5e6e959a189ba2992
ares.eigen.dat   f3451ae72f43511b578ceb9b97f5badf80df8676fa52081518776ed32c570a0e
```

- 夹具报告中的机器相关路径已改为相对路径；未改变数值、结构、状态和产物顺序。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_config.py tests/test_bands.py tests/test_export.py tests/test_fs.py tests/test_bands_cli.py -q`：
  `85 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`229 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`79 files already formatted`。
- CLI smoke：`bands extract` 文本/JSON、真实 bands/eigen、自旋/带/能量筛选、`--file`、
  `-o`/`--force` 和源文件保护均已验证。
