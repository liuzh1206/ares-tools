# pdos_si_gamma fixture

This directory contains real ARES projected-DOS output for T06-EXTRACT_DOS.

The run used a converged two-atom Si SCF state with a scalar NCPP setup. The
PDOS input requested an energy window from -10 to 10 eV with a 0.5 eV step and
produced 32 projected channels. `ares.toml` records the exact run input.

Included files:

- `ares.toml` — PDOS input.
- `ares.json` — report schema 1 (`calculation=pdos`).
- `ares.dos.dat` — total DOS schema 1, scalar, 4 columns.
- `ares.pdos.dat` — PDOS schema 1, 32 channels with labels.

The report's machine-specific absolute path strings (artifact paths,
source-validation source, and pseudopotential path) were rewritten to paths
relative to the input directory. No numeric, structural, status, or
artifact-order fields were changed.

The run's `.log`, `.eigen.dat`, density/wavefunction files, WFC directory,
structure, and pseudopotential are not committed. The report still declares
some of those paths; tests use them for missing-artifact coverage.

SHA-256 of the committed files:

```text
ares.toml       62dbbf8f0354065afed9b99a0e49ce6332a275f37d61c72f12f0620edd499bd9
ares.json       e11795096dab87e83cf96b9c4884385ac7246a170eba7ff9f26d9940fddd72f4
ares.dos.dat    5e859037dfc182491f161f129dfca392d8553ec63935c9d55cf534e9f555a501
ares.pdos.dat   739886ef1f9cbac2765492243dd9f435fe4b25d5b554f47cd59f8ababad5851f
```
