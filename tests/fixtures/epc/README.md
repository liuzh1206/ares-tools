# EPC result fixtures

- `elph_alpha2f.dat`, `elph_total_lambda.yaml`: real ARES-EPC outputs copied from
  `/home/lzh/Documents/Dev/ARES-EPC/example/03_superconductor/`.
- `phonon_spectrum.dat`, `phonon_dos.dat`, `phonon_thermal.yaml`, `sc_mad_tc.yaml`,
  `sc_eliashberg_tc.yaml`: compact schema fixtures written from the documented
  ARES-EPC output formats in `docs/en/user/03_reference/outputs.md`; they are not
  computed runs. Real phonon/thermal/superconductor outputs were not present locally.
- `input_keys.txt`: the 89 ARES-EPC input-key names from ARES-EPC `7907333`
  (`src/inputKeys.h`, copied via `utils/submit.py`); used to guard the generated
  input-key registry from drift.
- `epc_phonon_preprocess.in`, `epc_elph_preprocess.in`: preprocess examples copied from
  the local `pao-epc-demo` sample; comments were kept and inline `#`/`!` comments were
  added. `structFile` is a fixture placeholder (`ares.toml`) because the source template
  is supplied separately when preprocessing.
- `phonon_spectrum_connected.dat`, `phonon_dos_projected.dat`,
  `elph_phonon_mode_coupling.dat`, `elph_electron_self_energy.dat`,
  `sc_mcmillan_tc.yaml`, `sc_eliashberg_tc_search.dat`, and
  `sc_eliashberg_gap_t.dat`: compact schema fixtures written from the documented
  ARES-EPC output formats in `docs/en/user/03_reference/outputs.md`; they are not
  computed runs.
