# bands_o2_spin fixture

This directory contains real ARES collinear-spin band output for
T05-EXTRACT_BANDS.

The source was a two-atom O2 spin-polarized (nspin=2) SCF calculation followed
by a line-path bands run with 12 bands and nodes G, an unlabeled midpoint, and
L. `ares.toml` records the bands input.

Included files:

- `ares.toml` — bands input.
- `ares.json` — report schema 1.
- `ares.bands.dat` — bands schema 2 (spin up/down).
- `ares.eigen.dat` — eigen schema 1 with spin up/down Fermi metadata and
  `k_weight`/`weighted_occupation` marked `unavailable`.

The report's machine-specific absolute path strings (artifact paths,
source-validation source, and pseudopotential path) were rewritten to paths
relative to the input directory. No numeric, structural, status, or
artifact-order fields were changed.

The run's `.log`, projection file, WFC directory, binary density/wavefunction
files, structure, and pseudopotential are not committed. The report still
declares some of those paths; tests use them for missing-artifact coverage.

SHA-256 of the committed files:

```text
ares.toml        97cc9f7562a2d3ef5de2482316ec662091d2751787e44d017204d45af1f7a4a1
ares.json        2d123e7069426df52e031be07a16f47a74f61b30167910f896ffed3c57030c26
ares.bands.dat   19141c8fd2631fc621f5f04747ae77f8b6a3d0c22abd32a5e6e959a189ba2992
ares.eigen.dat   f3451ae72f43511b578ceb9b97f5badf80df8676fa52081518776ed32c570a0e
```
