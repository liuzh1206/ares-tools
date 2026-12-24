# pdos_o2_spin fixture

This directory contains real ARES collinear-spin projected-DOS output for
T06-EXTRACT_DOS.

The run used a converged two-atom O2 spin-polarized (nspin=2) SCF state with
PAW projectors and two explicit k points. The PDOS input requested an energy
window from -10 to 20 eV with a 0.5 eV step and produced 16 spin-resolved
channels, plus up/down total DOS columns. `ares.toml` records the exact run
input.

Included files:

- `ares.toml` — PDOS input.
- `ares.json` — report schema 1 (`calculation=pdos`).
- `ares.dos.dat` — total DOS schema 1, spin-polarized, 6 columns.
- `ares.pdos.dat` — PDOS schema 1, 16 channels with `s_z` and spin total
  columns.

The report's machine-specific absolute path strings (artifact paths,
source-validation source, and pseudopotential path) were rewritten to paths
relative to the input directory. No numeric, structural, status, or
artifact-order fields were changed.

The run's `.log`, `.eigen.dat`, density/wavefunction files, WFC directory,
structure, and pseudopotential are not committed. The report still declares
some of those paths; tests use them for missing-artifact coverage.

SHA-256 of the committed files:

```text
ares.toml       50b541c0d65418a840671a2e4f9263b24b1feb2cd5a8d3c7a057c64b61a19f66
ares.json       991fdcb76d2e859511bf65a08466966f292af5d3661ad2b070217c17d506817b
ares.dos.dat    7230188e07812e53a9492ef58f4d8a5b82a63ffc9996280c1af1382265eaeefa
ares.pdos.dat   98a702e74964163b808ec9e68241cf0b22525e6b63ca1e9a6717d24bad949a1a
```
