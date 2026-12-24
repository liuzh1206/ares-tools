# bands_si_gamma fixture

This directory contains real ARES band output for T05-EXTRACT_BANDS.

The run used a converged two-atom Si SCF electronic state and a line k path with
nodes G, an unlabeled midpoint, and L. The input uses numeric enum values and
the ARES line-path mixed-type node arrays; `ares.toml` records the exact run.

Included files:

- `ares.toml` — bands input.
- `ares.json` — report schema 1.
- `ares.bands.dat` — bands schema 1 (scalar, implicit spin 1).
- `ares.eigen.dat` — eigen schema 1 with `k_weight` and `weighted_occupation`
  marked `unavailable`.

The report's machine-specific absolute path strings (artifact paths,
source-validation source, and pseudopotential path) were rewritten to paths
relative to the input directory. No numeric, structural, status, or
artifact-order fields were changed.

The run's `.log`, projection file, WFC directory, binary density/wavefunction
files, structure, and pseudopotential are not committed. The report still
declares some of those paths; tests use them for missing-artifact coverage.

SHA-256 of the committed files:

```text
ares.toml        d34214fdb8889fc5d51c34f62ef9f75a4d8bdf48ed289423552e9beec5014974
ares.json        29a2a5c5f973b8d779dbb2d4d51ed619657658c73ef59aa9d2bc426936a43441
ares.bands.dat   803474549a66693f7ce7a3135df5b6ddab53e505708e184c8f794ee037888a39
ares.eigen.dat   0b691dbdf4d33a2767bd2736bac9725126912dc1f00b187dbcbb3528b72fde13
```
