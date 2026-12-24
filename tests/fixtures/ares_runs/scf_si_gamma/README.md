# scf_si_gamma fixture

This directory contains real ARES report output for T04-INSPECT.

The run was a two-atom Si SCF calculation at Gamma with LDA, 8 bands, stress
enabled, and a converged result. The complete ARES input is `ares.toml`.

Included files:

- `ares.toml` — input used for the run.
- `ares.json` — machine-readable report schema 1.
- `ares.eigen.dat` — eigenvalue artifact declared by the report.
- `ares.steps` — SCF step trace declared by the report.

The report's machine-specific absolute path strings (artifact paths and the
pseudopotential path) were rewritten to paths relative to the input directory.
No numeric, structural, status, or artifact-order fields were changed.

The run also wrote diagnostic and binary state files that are not committed:
`ares.log`, `ares.wfc/`, binary density/wavefunction files, and the structure and
pseudopotential inputs. The report still declares `ares.log` and
`ares.wfc/manifest.json`; tests use those absent entries to verify missing
artifact reporting. The omitted files are not needed to inspect the report.

SHA-256 of the committed files:

```text
ares.toml        fe5a12eddf9dd0fc3a35b27b3196344bc82cc46edea146816075e586b85477d6
ares.json        54c0a0132f15770b86e3ba01f9ef69e01d7d180fc6b59cd7f5d2d2f590c0fcee
ares.eigen.dat   f5c6f88619d2d33721d5a264d42193103ba04c2c761736dd015ba43602489f46
ares.steps       dc7e8193b5703a95f06eb3db788b3f6cd9be6e7b631c6b9359b2ed1951550f42
```
