# PAO result fixtures

- `workflow.pao.eps.dat`, `workflow.pao.dos.dat`: first 20 data rows of the real
  ARES-PAO output under `/home/lzh/Documents/test/ARES/pao-hk-parity-20261216/e3_pair_ares_clean_paoeig/`.
- `workflow.pao.pdos.dat`: the real header and first 5 data rows from the same directory.
- `workflow.pao.transport.dat`: the full real output from
  `/home/lzh/Documents/test/ARES/pao-hk-parity-20261216/e3_pair_ares/`.
- `workflow.pao.bands.dat` tests use the existing real ARES bands fixture
  `tests/fixtures/ares_runs/bands_si_gamma/ares.bands.dat`; PAO bands use the same
  ARES bands schema. The committed real `eps`/`dos`/`pdos`/`transport` files predate
  the ARES2026 whitespace-only `.dat` change; the readers accept both old tab and
  current fixed-width output.
- `workflow.pao.sigma.dat`, `derived`, `jdos`, `emissivity`, `emist`, `sigma_dc`,
  `hall`, `nernst`, `mobility`, `pbands`, `bocc`, `berry`, `chern`, `wilson`, `weyl`,
  `hall.ac`, `polarization`, `cond_*`, `linresp.*`, and `pdos.columns.tsv` are compact
  schema fixtures generated from the column lists and headers in ARES2026
  `crates/ares-pao/src/pao/output/`. They are not computed runs; they only cover plot
  dispatch, parsing and basic axis handling.
- `workflow.pao.pdos.columns.tsv` uses the current ARES2026 writer's tab-separated
  `# column` header with one compact row; it is not a computed run.
