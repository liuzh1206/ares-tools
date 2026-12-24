# ares-tools Agent Rules

Use this short contract with [DEVELOPMENT.md](DEVELOPMENT.md) for the toolchain, module
boundaries and checks. Read the [development workflow](docs/AI_END_TO_END_WORKFLOW.md) before
starting a feature or behavior change, and read the design section that owns the behavior in
[the design document](docs/architecture/ARES_TOOLS_DESIGN.md) and the
[software architecture](docs/architecture/SOFTWARE_ARCHITECTURE.md). Place new source code
according to the [source architecture](docs/architecture/SOURCE_ARCHITECTURE.md). Write Python that follows the [coding standards](docs/guides/CODING_STANDARDS.md) and
[project standards](docs/guides/PROJECT_STANDARDS.md).

## Most Important Rules

1. Evaluate requests critically. Never flatter, rubber stamp or comply unthinkingly.
2. The design document is the contract. If implementation needs behavior the design does not
   specify, resolve it in the design and its open-questions record before relying on a guess.
3. Use the task protocol for every new capability, parser/schema change, config behavior or
   CLI-surface change: isolated branch, R0 task documents, then one verifiable stage per commit.
   Small documentation or typo fixes may be a single commit without the task trio.
4. Test-first work is welcome. Never add a public API or compromise module boundaries solely
   for test convenience.
5. Derive ARES filenames, report fields, units and format versions from real ARES output and
   the ARES input/output specification. Never guess them or parse `.log` for scientific data.
6. ARES TOML input accepts both the official uppercase block/key names and their canonical
   lowercase names, but enum values are numeric only; booleans accept `true`/`false` or `1`/`0`.
   Generated TOML always uses uppercase names, numeric enum codes and `true`/`false`.

## Local context

Use the shared, **untracked** `arestools-local-notes/context/` directory for local session
notes, following the [context procedures](docs/AI_END_TO_END_WORKFLOW.md#local-context).

- Run **Bootstrap** only on an explicit user request. Recover read-only and report in chat.
- Run **Handoff** only on an explicit user request. Update local context only, without a Git
  commit. Create or change `LATEST.md` only on Handoff or an explicit request to update it.
  Starting a session, compaction, a stage boundary or a task switch never triggers either
  operation.
- At stage close, review `DECISIONS.md` and `PITFALLS.md`. Search both first and improve the
  existing entry for the same decision or underlying issue. A review can result in no changes.
  Keep task evidence in the tracked task documents.

## Workspace rules

- This is a pure Python package with a `src/` layout. `pyproject.toml` owns metadata,
  dependencies, the console script and test/lint configuration.
- Base runtime dependencies are `numpy` and `toml`. `matplotlib` is the optional `plot` extra;
  `seekpath` is the optional `kpath` extra. Never import `spglib` directly or make `matplotlib`/
  `seekpath` base dependencies. Do not add pandas, pymatgen, ASE, Rust or PyO3; a new dependency
  needs a design decision first.
- `ares/vocabulary.py` is the single source for ARES names, scopes and enum codes. Read and
  write ARES TOML only through it; never hardcode a name or numeric code in another module.
- Keep the module boundaries in [DEVELOPMENT.md](DEVELOPMENT.md#architecture-rules). The CLI
  parses arguments and dispatches; it does not own business logic.
- Follow the [source architecture](docs/architecture/SOURCE_ARCHITECTURE.md) for package
  layout, import direction and where new modules or subpackages belong.
- The package handles inputs, configuration, parsing, export and plotting only. It does not run
  ARES or DFT, submit jobs, read wavefunctions or PAO data, or reconstruct PAW augmentation.
- Never overwrite data or configuration silently. Configuration writes use backups and atomic
  replacement. Data goes to stdout and diagnostics to stderr. Non-TTY runs never wait for input.
- Keep the package importable without optional dependencies after every stage.

## Commands

Run from the repository root after `python -m pip install -e ".[dev]"`:

```bash
python -m pytest
ruff check .
ruff format --check .
```

Install the optional plot dependency with `python -m pip install -e ".[dev,plot]"` and the
optional path dependency with `python -m pip install -e ".[dev,kpath]"`. Run `arestools --version`
and the affected subcommands for CLI changes.

## Documentation rules

- Keep this contract, `DEVELOPMENT.md` and the workflow in English. Task documents in
  `docs/architecture`, `docs/implementation-notes`, `docs/testing` and `docs/open-questions`
  default to Chinese unless the user requests another language. Preserve identifiers, paths,
  units, commands and evidence.
- Write Git subjects and optional bodies in English unless explicitly directed otherwise. Use
  `type(scope): description` with an imperative description, e.g.
  `feat(config): derive fixed-potential configurations`. Push only on an explicit request.
- Keep [README.md](README.md) concise and user-facing. Put toolchain, module and verification
  conventions in `DEVELOPMENT.md` and task procedures in the workflow.
- Keep code and project rules in the coding and project standards under `docs/guides/`; keep
  architecture decisions in the software architecture.
- Update `AGENTS.md` and `DEVELOPMENT.md` together when repository conventions change.
- Update the design and its open question when a confirmed decision changes behavior, and keep
  the [documentation index](docs/README.md) current.

## Verification

- Normal verification is `python -m pytest`, `ruff check .` and `ruff format --check .`.
- Follow the coding and project standards for style, public interfaces, data formats, tests and
  release or compatibility changes.
- Reproduce ARES format behavior with real fixtures, not hand-written guesses, before closing a
  parser or schema stage. Record fixture provenance in the task testing document.
- Run core tests without `matplotlib`/`seekpath`, and run the `plot`/`kpath` tests when their
  extras are installed. A plotting command without `matplotlib` must exit `6` and include
  `python -m pip install "ares-tools[plot]"` in its hint. Report skipped, ignored or blocked
  coverage explicitly.
- A stage is complete only when its acceptance rows have evidence, code and documents agree,
  and the worktree contains no unrelated changes.
