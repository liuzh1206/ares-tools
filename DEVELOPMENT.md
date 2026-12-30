# Development

## Toolchain and source of truth

- The package requires Python >= 3.10 as declared in [pyproject.toml](pyproject.toml).
  The verified CI matrix is Python 3.10 through 3.15 on Ubuntu; the decision is recorded in
  OQ-07. On Python 3.10, pip resolves dependency versions that still support 3.10 (the latest
  `ase` release requires Python 3.11).
- `pyproject.toml` owns package metadata, dependencies, the `arestools` console script, pytest
  configuration and ruff configuration. Keep the `src/` layout.
- Use a project-local virtual environment. Do not commit `.venv/` or local notes.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -U pip
python -m pip install -e ".[dev]"
```

CI runs the same install, test, lint and format commands on Python 3.10 through 3.15.

- Dependencies are intentionally not exact-pinned; `pyproject.toml` declares the tested lower
  bounds and pip resolves versions. Record installed versions in test evidence when a result
  depends on them.
- Do not introduce an alternative build or dependency owner. Use `pyproject.toml` and pip.

### Runtime dependencies

| Package | Role |
| --- | --- |
| `numpy` (`>=1.26.4`) | Numeric arrays for parsed scientific data |
| `toml` (`>=0.10.2`) | Parsing and validating TOML input and fragments |
| `ase` (`>=3.24`) | Automatic 1D/2D/3D high-symmetry path backend |
| `matplotlib` (`>=3.8.4`) | Plotting layer |

ASE and matplotlib are base dependencies; installing the base package enables both automatic
k-point paths and plotting. ASE also pulls SciPy, which is not imported directly by this
project. `spglib` is not a direct dependency and must not be imported by this project. ASE and
matplotlib are imported only inside the code path that needs them. `OptionalDependencyError` and
exit code `6` remain reserved for future optional dependencies, not for ASE or matplotlib.

### Development dependencies

| Package | Role |
| --- | --- |
| `build` | Build sdist/wheel for packaging verification |
| `pytest` | Unit, parser, CLI and plotting tests |
| `ruff` | Lint and format gate |
| `twine` | Check built distribution metadata before release |

## Architecture rules

Module ownership follows the [design](docs/architecture/ARES_TOOLS_DESIGN.md#3-总体结构). The
exact source layout, dependency direction and rules for adding new modules or subpackages are
in the [source architecture](docs/architecture/SOURCE_ARCHITECTURE.md). The quick reference is:

| Source path under `src/ares_tools/` | Responsibility |
| --- | --- |
| `cli/` | Argument parsing, subcommands, menu and exit-code mapping |
| `core/errors.py` | Error types and exit codes |
| `core/fs.py` | Path resolution, atomic writes, backups and stdout/file output |
| `core/schemas.py` | Data-file versions, columns, units and export contracts |
| `core/export.py` | `Dataset` to CSV/TSV/JSON serialization |
| `core/toml_render.py` | Readable TOML rendering for generated inputs and k-point fragments |
| `run.py` | Thin `AresRun`/`ResultReader` facades over run inspection and result lookup |
| `ares/config.py` | Structured TOML reading, generation, derivation and safe application |
| `ares/kpoints.py` | `[kpoints]` fragments and line paths |
| `ares/structures.py` | ares.cell structure reading |
| `ares/vocabulary.py` | ARES block/key names, table scopes and enum permanent codes |
| `ares/input.py` | Mutable `AresInput` object, template wrappers and vocabulary-aware parameter edits |
| `ares/epc.py` | ARES-EPC control-input key registry, model and generation |
| `ares/input_comments.py` | Field comments for generated ARES PAO and ARES-EPC inputs |
| `ares/artifacts.py` | Run context, report/artifact discovery and resolved data-source location |
| `ares/input_state.py` | ARES input calculation-state parsing and PAO snapshot effective view |
| `ares/postprocess.py` | Supported result kinds enabled by an ARES or ARES-EPC input |
| `results/bands.py` | Band/eigenvalue reading, filtering and export |
| `results/dos.py` | DOS/PDOS reading, filtering and export |
| `results/optics.py` | `.optics.dat` reading and export |
| `plotting/` | Matplotlib plots over already-parsed data |

Keep these boundaries:

- `cli` maps arguments to one module call and maps failures to exit codes. It does not parse
  scientific files or build configuration values.
- `ares/artifacts.py` is the only module that locates run files. Other modules accept resolved
  paths and never guess filenames. Every result post-processing/plotting command and menu form
  must use `resolve_data_source`: input-config outdir/prefix first, outdir search only when
  neither config nor CLI supplies a prefix. If multiple prefixes are then found, fail and ask
  for `--prefix`; an explicit config/CLI prefix disambiguates. `--file` is the explicit fallback.
  Menu forms auto-fill `Prefix` from config or a unique directory match, and color the Prefix
  field as an error when a directory-only search has multiple prefixes. ARES-EPC results use
  the same resolver's fixed-filename mode without a prefix or report. Do not add a second
  locator.
- `ares/config.py` reads, generates, derives and applies configuration; it does not reproduce ARES's
  full scientific validation.
- Input generation writes required workflow fields and the owning program's documented defaults
  for the selected calculation type; enabled feature/method defaults are filled only when the
  key is missing. Explicit source, CLI, menu and API values win. Use only documented defaults,
  never invented `automatic` values or `false` for disabled features. PAO property defaults
  (`PAO_PROPERTY_DEFAULTS`) and ARES-EPC defaults (`EPC_PROFILE_DEFAULTS`/
  `EPC_FEATURE_DEFAULTS`/`EPC_METHOD_DEFAULTS`) are the reference implementations. Generated
  inputs include field comments from `ares/input_comments.py` by default: inline comments for
  ARES TOML and ARES-EPC, never invented descriptions; API writers accept `comments=False`;
  enum fields spell out their code meanings.
- `ares/vocabulary.py` is the only owner of ARES input spelling: uppercase and canonical
  lowercase names, table scopes and enum codes maintained from the ARES input specification.
  Reading accepts uppercase or canonical lowercase names, ARES enum words or numeric codes, and
  `true`/`false` or `1`/`0` booleans; generated TOML always writes uppercase names, numeric enum
  codes and `true`/`false`. ARES2026 plain-string enums with no numeric code (`pao_jdos_smeartype`,
  `pao_linear_response_kind`) keep their documented word.
  Business modules never hardcode names or codes.
- `ares/kpoints.py` emits `[kpoints]` TOML fragments, not a complete `ares.toml`.
- `results/bands.py`, `results/dos.py` and `results/optics.py` read, filter and export data
  without physical correction.
- `plotting/` consumes parsed data and never parses raw files.
- `ares/structures.py` reads structures for k-point and config generation without modifying them.
- `core/` is shared infrastructure and must not import `ares`, `results`, `plotting` or `cli`.

## Development standards

- [Coding standards](docs/guides/CODING_STANDARDS.md) cover Python style, typing, errors,
  public interfaces, tests and comments.
- [Project standards](docs/guides/PROJECT_STANDARDS.md) cover package structure, compatibility,
  dependencies, documentation, Git and release rules.
- [The design](docs/architecture/ARES_TOOLS_DESIGN.md) is the behavior contract; the
  [source architecture](docs/architecture/SOURCE_ARCHITECTURE.md) owns module placement.

## Public interfaces

- CLI: the `arestools` console script and `ares_tools.cli:main(argv) -> int`; exit codes
  `0`–`6` follow design section 4.4.
- Python: `AresRun` and `ResultReader` for location-bound inspection/result access;
  `AresInput`/`EpcInput` for editable inputs; `build_init_config`, `build_derived_config`,
  `build_pao_config`, `check_config`, `inspect_run`, `main` and `__version__`; structure
  functions `read_structure`, `render_structure`, `write_structure`, `supercell`, `fix_atoms`,
  `vacuum` and `align_z`.
- File contracts: ARES TOML input spelling and emitted form, report schema 1, result data
  schemas, CSV/TSV/JSON exports, and plotting outputs.
- Internal modules and private helpers are not stable. Changing a public name, argument,
  exit code, schema or format needs a design/open-question record and a migration note.

## Behavior and safety invariants

- Exit codes follow design section 4.4: `0` success, `2` usage, `3` input/configuration, `4`
  missing or unsupported artifact, `5` write conflict/permission/I/O, `6` missing optional
  dependency. Every nonzero exit prints an actionable remedy to stderr.
- Configuration writes back up to `ares.toml.bak` or a non-overwriting numbered backup, write a
  temporary file, then replace atomically. `config apply` refuses to replace an existing top-level
  section without `--replace` and rejects unsupported nesting explicitly.
- Data exports carry schema, kind, units, columns and spin metadata. CSV/TSV headers and JSON
  top-level fields follow design section 7.6. Floating-point precision is preserved. A
  malformed row or unsupported version fails; it is not skipped.
- The internal derived-config builder follows T10/T25. Fixed-potential targets require an SCF
  source and preserve source-state fields; `bands`/`nscf` require line or explicit k-points
  (direct values or a fragment). Public fixed-potential generation uses `nscf`; the
  `config derive` CLI no longer exists.
- Use `Agg` for matplotlib by default and save files. `--show` is explicit. Plotting never
  rewrites units or data.
- Do not parse `.log` files for scientific data. Do not read `aresbin`, PAO, WFC or PAW
  augmentation data in this package.
- Interactive-menu operations with settings use stateful forms. The form owns a draft in the
  menu session, shows a persistent `Current settings` summary, retains every value when a CLI
  command fails, and exits only after success. New menu features must use the same form model;
  they must not lose settings between prompts or return to the parent menu on failure. The menu
  still prints the equivalent CLI argv and calls the shared `main(argv)`; it never reimplements
  business validation. Source-derived values auto-populate only menu-editable fields and stay
  neutral until manually edited; unshown source settings must still be preserved in generated
  inputs in uppercase. Unusable or confirmation-required source values (for example, bands
  k-points from an SCF source) remain warning-colored until set manually. Help/Version are
  stateless exceptions.
- When a menu form reads an input configuration, parse the calculation state with
  `ares/input_state.py`. Result forms offer only the supported kinds enabled by the input
  (`ares/postprocess.py`) and select multiple kinds by number, range or name; generation forms
  auto-fill only menu-editable source settings. Missing input keeps the manual behavior, while
  an existing invalid input shows an error and retains the form. Single-kind result output
  behavior stays unchanged; multiple result kinds write one file per kind and treat `-o` as a
  directory.
- Out-of-scope features listed in design section 2.2 stay out of the package unless the design
  changes first.

## Testing and fixtures

- Tests live under `tests/`; real ARES output fixtures live under `tests/fixtures/ares_runs/`
  and structure fixtures under `tests/fixtures/structures/`. Name test files and tests by the
  behavior they check.
- Use real, small ARES outputs as golden fixtures. Record the input, units, extraction command
  and any checksum in the task testing document. Do not commit
  restricted VASP material, wavefunctions or oversized binaries.
- Cover parser units, CLI integration, config safety, k-point generation, plotting smoke tests
  and packaging when the affected scope requires them. The required CLI properties are
  non-TTY operation, clean stdout with `--output -`, stable `--json`, and documented exit codes.
- Tests run offline and non-interactively. Never require an ARES executable or solver run.
- Headless plotting uses `Agg`. When the home configuration directory is read-only, set
  `MPLCONFIGDIR` to a writable temporary directory. Matplotlib is a base dependency, so
  this applies to normal installs.

## Verification

Normal checks:

```bash
python -m pytest
ruff check .
ruff format --check .
```

For CLI changes also run `arestools --version` and the affected subcommands. For input API
changes run `tests/test_python_input.py`. For packaging or release changes, build and install
the distribution in a clean environment and verify `arestools --version` there.

Use the pre-commit sequence in
[the workflow](docs/AI_END_TO_END_WORKFLOW.md#pre-commit-sequence). Do not weaken assertions,
skip needed checks or claim unrun tests passed.

## Packaging

```bash
python -m build --no-isolation
python -m twine check dist/*
```

## Documentation ownership

| Location | Responsibility |
| --- | --- |
| [README.md](README.md) | User-facing purpose, installation and planned commands |
| [AGENTS.md](AGENTS.md) | Short operating contract and entry points |
| `DEVELOPMENT.md` | Toolchain, module boundaries, dependencies and verification |
| [Python API](docs/guides/PYTHON_API.md) | Scripting inputs, location-bound result readers and data access |
| [AI workflow](docs/AI_END_TO_END_WORKFLOW.md) | Branch isolation, R0, stages and evidence |
| [docs/architecture](docs/architecture/) | Design and task requirements |
| [docs/guides](docs/guides/) | User guides, coding standards and project standards |
| [docs/implementation-notes](docs/implementation-notes/) | Task status, stage history and recovery point |
| [docs/testing](docs/testing/) | Reproducible evidence and coverage gaps |
| [docs/open-questions](docs/open-questions/) | Alternatives, decisions, unresolved questions and impact |
