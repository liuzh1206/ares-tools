"""Field comments for generated ARES PAO and ARES-EPC inputs.

PAO descriptions follow ARES2026 `PaoConfig` (d9745854e); ARES-EPC descriptions
follow ARES-EPC `7907333` `src/inputKeys.h`.
"""

from __future__ import annotations

from types import MappingProxyType

__all__ = [
    "EPC_COMMENT_COLUMN",
    "EPC_KEY_COMMENTS",
    "FIELD_COMMENT_COLUMN",
    "PAO_FIELD_COMMENTS",
]

FIELD_COMMENT_COLUMN = 32
EPC_COMMENT_COLUMN = 40

PAO_FIELD_COMMENTS = MappingProxyType(
    {
        "PAO.PAOMOD": (
            "Mode codes: 0=off, 1=run (assemble the pair), 2=files (post-process the pair on disk)."
        ),
        "PAO.PAOBAS": "Basis codes: 0=auto, 1=UPF, 2=generated radial tables.",
        "PAO.PAOPTH": "PAO basis threshold.",
        "PAO.PAOSHF": "Shift codes: 0=projector, 1=overlap, 2=none.",
        "PAO.PAOBSP": "Root of the PAOFLOW two-column radial tables.",
        "PAO.PAOBPR": "Basis preset codes: 0=minimal, 1=standard, 2=extended, 3=explicit.",
        "PAO.PAOBSH": "Explicit per-element shell labels; overrides the preset for that element.",
        "PAO.PAOPSO": "Pseudo-orbital codes: 0=auto, 1=UPF, 2=table.",
        "PAO.PAOSEV": "Numeric completion energy in eV; `None` uses the automatic band edge.",
        "PAO.PAOOUT": "PAO output directory.",
        "PAO.PAONSP": "Number of spinor components: 1 or 2.",
        "PAO.PAOINT": "Writes the real-space pair `.pao.hr.tb`/`.pao.sr.tb` (T24a).",
        "PAO.PAOHFF": "Writes the odd-padded full-grid FFT `HRs` table `<prefix>.pao.hr.full.dat`.",
        "PAO.PAOPD": "Enables the position-dipole velocity correction in optics and transport.",
        "PAO.PAOPDL": "`None` is `full`; the other accepted value is `intra-atomic`.",
        "PAO.PAOPDR": "`None` is `on-grid`; the other accepted value is `operator`.",
        "PAO.PAOPDQ": "Radial Bessel transform upper limit.",
        "PAO.PAOPDN": "Radial Bessel transform point count.",
        "PAO.PAOPDT": "Route tolerance; `None` follows the selected route.",
        "PAO.PAODSG": "DOS sampling mesh; `None` keeps the declared mesh (PAOFLOW uses `E_k`).",
        "PAO.PAOOPT": "Writes `.pao.eps.dat`, `.pao.sigma.dat` and `.pao.jdos.dat`.",
        "PAO.PAOTRN": "Writes `.pao.transport.dat`.",
        "PAO.PAOOGD": "Optical sampling mesh; `None` doubles each declared axis.",
        "PAO.PAOETA": "Interband Lorentz broadening in eV.",
        "PAO.PAOENE": "PAOFLOW `[emin, emax, ne]` frequency grid in eV.",
        "PAO.PAOISM": "PAOFLOW `intrasmear` in eV.",
        "PAO.PAODGS": "PAOFLOW optics Gaussian `degauss` in eV.",
        "PAO.PAOJDK": "JDOS smearing kernel: gauss or lorentz.",
        "PAO.PAOEMV": "PAOFLOW `emissivity=True` derived-spectrum output.",
        "PAO.PAOCON": "PAOFLOW direct Kubo conductivity output.",
        "PAO.PAOCNE": "Direct-conductivity `[emin, emax, ne]` energy grid.",
        "PAO.PAOCDL": "Direct-conductivity fixed-width broadening in eV.",
        "PAO.PAOCCP": "`None` selects the six `[0,0],[1,1],[2,2],[0,1],[0,2],[1,2]` components.",
        "PAO.PAOTAU": "Constant relaxation time in fs.",
        "PAO.PAOTMP": "Transport temperature in K.",
        "PAO.PAOPBD": "`K_POINTS crystal` body for the projected bands; `Some` enables them.",
        "PAO.PAOBOC": "Writes `.pao.bocc.dat`.",
        "PAO.PAOEXT": "Applies the on-site external field transform (T25b).",
        "PAO.PAOEXU": "Non-self-consistent external Hubbard U in eV, per matrix channel.",
        "PAO.PAOEFD": "Electric field in eV/Angstrom, Cartesian; a rigid on-site step.",
        "PAO.PAOBFD": "Zeeman energy scale `g mu_B B` in eV, Cartesian.",
        "PAO.PAOSOC": "Doubles a scalar basis and adds the ad-hoc `lambda L.S` (T25b).",
        "PAO.PAOLAP": "p-shell SOC strength in eV.",
        "PAO.PAOLAD": "d-shell SOC strength in eV.",
        "PAO.PAOSTH": "Quantisation-axis polar angle in rad.",
        "PAO.PAOSPH": "Quantisation-axis azimuth in rad.",
        "PAO.PAOJLM": "Rotates a Coupled-basis pair from the J basis to the lm basis.",
        "PAO.PAOADP": (
            "Yates adaptive broadening of the DOS/PDOS, optics dielectric and "
            "transport kernels (PAOFLOW `adaptive_smearing()`)."
        ),
        "PAO.PAOALP": "Yates coefficient; `None` takes the kernel default.",
        "PAO.PAOFLR": (
            "Width floor in eV; `None` uses no floor for the DOS and the "
            "frequency-grid spacing for the optics dielectric."
        ),
        "PAO.PAOTOP": "Writes `.pao.berry.dat`/`.pao.chern.dat`/`.pao.wilson.dat`/`.pao.weyl.dat`.",
        "PAO.PAOTPM": (
            "Topology codes: 0=berry, 1=chern, 2=wilson, 3=weyl, 4=spin_hall, "
            "5=orbital_hall, 6=anomalous_hall, 7=rashba_edelstein, 8=spin_texture, "
            "9=orbital_texture, 10=berry_phase, 11=mirror_chern, 12=z2, "
            "13=linear_response."
        ),
        "PAO.PAOTPL": "Plane codes: 0=xy, 1=yz, 2=zx.",
        "PAO.PAOTPG": (
            "`[N1, N2]` plane sampling; `None` keeps the declared mesh.  For "
            '`pao_berry_kspace_method = "track"` this is `[nk1, nk2]`; for '
            '`"circle"` it is `[nk, 1]`.'
        ),
        "PAO.PAOTPP": "`K_POINTS crystal` body for the Berry path; only with `berry`.",
        "PAO.PAOTPS": "Weyl box partition.",
        "PAO.PAOTPN": "Occupation override; `None` derives it from the electron count.",
        "PAO.PAOTPK": "Fixed third crystal coordinate of the plane.",
        "PAO.PAOBCL": (
            "PAOFLOW `berry_phase(closed=...)`: the open path is closed by the "
            "boundary link `L(C_last, C_first)`. The Berry phase entry point forces "
            "this off when the first and last Cartesian contour points coincide "
            "(`topology/do_berry_phase.py:279`); only `berry_phase` reads it."
        ),
        "PAO.PAOBRM": (
            "Berry method codes: 0=berry (ordinary phase), 1=zak (adds the "
            "boundary-link exp(-i G.tau) factor)."
        ),
        "PAO.PAOBKM": (
            "Berry k-space codes: 0=path, 1=track, 2=circle, 3=square; omitted "
            "keeps the legacy path/square inference."
        ),
        "PAO.PAOBRA": "PAOFLOW `berry_phase(kradius=...)`, crystal coordinate radius.",
        "PAO.PAOBCN": "PAOFLOW `berry_phase(kcenter=...)`, crystal coordinate center.",
        "PAO.PAOBTS": (
            "ARES representation of the PAOFLOW track callback `kpath_funct(k)`: "
            "every path point is `base + k * step` with `k = linspace(0, 1, nk2)`."
        ),
        "PAO.PAOBTP": (
            "A pre-sampled arbitrary track callable table, used instead of the "
            "base-path/step form when set.  The file carries `nk2` paths, each with "
            "`nk1 + 1` crystal k-points."
        ),
        "PAO.PAOBEI": (
            "PAOFLOW `berry_phase(eigvals=...)`: write per-band phases instead of the scalar phase."
        ),
        "PAO.PAOBCG": (
            "PAOFLOW `berry_phase(contin=...)`: make the track phase table "
            "continuous by `2 pi` shifts.  Only track reads it."
        ),
        "PAO.PAOBND": "Writes `.pao.bands.dat`/`.pao.bands.eigen.dat` along the `[kpoints]` line.",
        "PAO.PAODOS": "Writes `.pao.dos.dat`/`.pao.pdos.dat`.",
        "PAO.PAODBL": "Target supercell multiples `[n1, n2, n3]`; `[1, 1, 1]` is no-op.",
        "PAO.PAOCUT": "Clears the `H`/`S` blocks with `R_i != 0` on the selected axes.",
        "PAO.PAOZ2P": "Writes the Z2Pack/Wannier90 `.hr` real-space table.",
        "PAO.PAOHK": "Writes the post-transform k-space Hamiltonian as a text `.tb` table.",
        "PAO.PAOSPR": "Sparse package codes: 0=off, 1=save, 2=load.",
        "PAO.PAOAPJ": "Reads a QE `atomic_proj.xml` instead of projecting the wavefunctions.",
        "PAO.PAOSYM": "Averages the real-space pair over the detected space group (T25d).",
        "PAO.PAOEMS": "Writes the effective-mass table (T26).",
        "PAO.PAOFS": "Fermi-surface window `[fermi_dw, fermi_up]` in eV; `Some` enables it.",
        "PAO.PAODEN": "Writes the real-space electron density as XSF (T26).",
        "PAO.PAOIPR": "Writes the inverse participation ratio table (T26).",
        "PAO.PAODOP": "Doping concentrations in cm^-3; `Some` enables the scan (T26).",
        "PAO.PAODPE": (
            "`[emin, emax, ne]` of the doping DOS grid, in eV.  PAOFLOW "
            "`doping(emin, emax, ne)`; independent of the DOS/PDOS grid."
        ),
        "PAO.PAOWFN": "A `K_POINTS crystal` path for the wavefunction site projection (T26).",
        "PAO.PAOKAP": "Writes `.pao.kappa.dat` (T27).",
        "PAO.PAOHAL": "Writes `.pao.hall.dat` and `.pao.nernst.dat` (T27).",
        "PAO.PAOMOB": "Writes `.pao.mobility.dat` (T27).",
        "PAO.PAOTRT": "Temperature axis `[low, high, count]` in K; `Some` enables the scan.",
        "PAO.PAOTRM": "Chemical-potential axis `[low, high, count]` in eV relative to E_F.",
        "PAO.PAOTE": "PAOFLOW `transport(emin, emax, ne)` default grid in eV.",
        "PAO.PAOSCT": "JSON scattering channels; `None` keeps the constant `pao_tau_fs`.",
        "PAO.PAORSG": "`[N1, N2, N3]` three-dimensional response sampling (T28).",
        "PAO.PAORSE": "`[emin, emax, ne]` in eV relative to the Fermi level (T28).",
        "PAO.PAORSC": "`[flow, field, spin]` triples, zero-based (T28).",
        "PAO.PAORDL": (
            "Imaginary broadening `delta` of the Hall curvature denominator, in eV. "
            "`0` keeps the bare `(E_m - E_n)^2` kernel; PAOFLOW's `delta` default "
            "is `0.05` eV. Hall modes only (`T28`)."
        ),
        "PAO.PAOR2": "Thin-layer normalization for SHC/OHC Hall responses (T28/E4).",
        "PAO.PAORA": "PAOFLOW `do_ac` frequency Hall output.",
        "PAO.PAOLK": "Linear-response kind: shc, ahc, ree, or cond (default shc).",
        "PAO.PAOLG": "Linear-response coupling constant in eV.",
        "PAO.PAOLE": "Linear-response [emin, emax, ne] grid in eV.",
        "PAO.PAOL2": "Enable the two-dimensional linear-response normalization.",
        "PAO.PAOLT": "Enable the T-odd linear response.",
        "PAO.PAOLF": "Use the full chi2 linear response.",
        "PAO.PAOLI": "Include the intraband linear response.",
        "PAO.PAOLN": "Include the interband linear response.",
        "PAO.PAOLC": "Linear-response [flow, field, spin] component triples.",
        "PAO.PAOWR": (
            "Explicit Weyl chirality-sphere radius; `None` uses PAOFLOW's effective fixed 5e-3."
        ),
        "PAO.PAOWS": "Expand Weyl candidates by the detected space group.",
        "PAO.PAORS": "Add the Resta polarization table to `berry_phase`.",
        "PAO.PAORK": "Resta sampling count; `0` uses the declared mesh.",
        "PAO.PAODSE": (
            "`[emin, emax, ne]` of the PAO DOS/PDOS energy grid, in eV. "
            "Independent of `[OUT] dos_*` (the plane-wave DOS contract) and of "
            "`pao_dos_delta`: `emax` is clipped at the PAO completion energy, and "
            "the grid is PAOFLOW's `linspace(emin, min(emax, shift), ne)`."
        ),
        "PAO.PAODDL": (
            "Gaussian width `delta` of the fixed-kernel PAO DOS/PDOS, in eV. "
            "Independent of the energy-grid spacing; PAOFLOW's `dos()` default is "
            "`0.01` eV."
        ),
        "PAO.PAOACB": "Enables the ACBN0 evaluation and (for `max_iter > 1`) outer loop.",
        "PAO.PAOABI": "Outer-loop iteration limit; `1` evaluates once without re-solving DFT.",
        "PAO.PAOABT": "`max |dU_eff|` convergence threshold, in Ha.",
        "PAO.PAOABM": "Linear mixing applied to `U_eff` only.",
        "PAO.PAOEAC": "Enables the intersite V and the joint U+V loop (T29a).",
        "PAO.PAOEMI": "Joint-loop iteration limit.",
        "PAO.PAOETL": "Joint-loop convergence threshold in Ha.",
        "PAO.PAOEMX": "Linear mixing applied to both U_eff and V.",
        "PAO.PAOVCT": "Automatic V pair cutoff in Angstrom.",
        "PAO.PAOVIN": "Initial intersite V in Ha.",
        "PAO.PAOVPR": "Explicit intersite pair file.",
        "PAO.PAORST": "Raw ACBN0 restart codes: 0=off, 1=save, 2=load.",
        "PAO.PAORDI": "Raw ACBN0/ACBN0 restart directory.",
        "PAO.PAOHCD": "Writes the external HUBBARD card and optional `.occ`.",
    }
)

EPC_KEY_COMMENTS = MappingProxyType(
    {
        "calcType": "Workflow: phonon, elph, or superconductor.",
        "calcMethod": (
            "phonon/elph: diagonal or nondiagonal; superconductor: MAD, McMillan, or Eliashberg."
        ),
        "calcRun": (
            "Run stage: preprocess or postprocess; preprocess writes the DFT inputs, "
            "postprocess reads the results."
        ),
        "structFile": "Structure file; its format follows dftCode.",
        "elementsName": (
            "Element names; detected from the structure file when omitted. "
            "dftCode=qe: one element per ATOMIC_SPECIES line (labels Fe1, Fe2 -> "
            "Fe, Fe)."
        ),
        "findPrimitiveCell": "Reduce the structure to its primitive cell.",
        "idealizeStructure": "Symmetrize the structure.",
        "dftCode": "External DFT interface: vasp, qe, ares, or acnn.",
        "dftForceFile": (
            "DFT force output file, for dftCode=acnn. Not a key for vasp "
            "(vasprun.xml), qe (<outdir>/<prefix>.xml of structFile) or ares "
            "(<outdir>/<prefix>.json of structFile)."
        ),
        "usePolarLongRange": "Polar long-range correction for diagonal and non-diagonal phonons.",
        "polarDataFile": (
            "Born charges and dielectric tensor; read only with usePolarLongRange=true."
        ),
        "bornChargeSumRule": (
            "Born charge sum rule: none or simple; simple subtracts the mean Born tensor."
        ),
        "superMatrix": "Supercell matrix of the diagonal method.",
        "useCentralDiff": "Central instead of forward finite differences.",
        "forceExplicitMinusDisplacement": (
            "Explicit minus displacements with central "
            "differences instead of symmetry-reduced ones."
        ),
        "useSymmetry": (
            "Use crystal symmetry; in elph postprocess it also turns on the EPC "
            "site-symmetry projection (unless restart = elph)."
        ),
        "useTimeReversalSymmetry": "Use time-reversal symmetry.",
        "projectEpcSiteSymmetryBandRange": "Band window of the site-symmetry projection.",
        "epcSiteSymmetryProjectionMode": "Average every task (full) or only star representatives.",
        "symTolerance": "Symmetry search tolerance (spglib symprec, a Cartesian distance).",
        "minSupercellLength": "Minimum supercell length of the nondiagonal method.",
        "kMesh": "Electron k mesh of the EPC calculation.",
        "qMesh": "Commensurate q mesh of the nondiagonal method.",
        "dispAmplitude": "Finite-displacement amplitude.",
        "dispDirection": "Displacement direction.",
        "acousticSumRule": "Acoustic sum rule: none, simple, crystal, or all.",
        "scfKPointsMode": (
            "SCF k-mesh mode: spacing, bvk, or folded; how the SCF k meshes of the "
            "written cells follow the structure mesh."
        ),
        "qMeshFine": "Fine q mesh of the phonon thermal and DOS calculations.",
        "qMeshFineShift": "Shift of the fine q mesh.",
        "minPhononFreq": (
            "Lowest phonon frequency kept by thermal, EPC mode projection, and EPC properties."
        ),
        "calcPhononThermal": "Phonon thermal properties.",
        "tempRange": "Temperature grid of the thermal properties.",
        "calcPhononDos": "Phonon density of states.",
        "dosRange": "Frequency grid of the phonon DOS.",
        "calcPhononSpectrum": "Phonon band structure.",
        "highSymmetryPathPointsFrac": "High-symmetry path of the phonon spectrum.",
        "highSymmetryPathPointsSymbol": "Labels of the high-symmetry points.",
        "phononDosSmearingWidthTHz": "Gaussian smearing width of the phonon DOS.",
        "alpha2FSmearingWidthTHz": "alpha2F smearing width.",
        "restart": (
            "Restart mode: none computes U/V and g; uv rebuilds g from the U/V HDF5 "
            "files; elph reads the final g from elph_matrix.h5."
        ),
        "checkProjectability": "Check overlap projectability/completeness.",
        "projectabilityTolerance": "Projectability failure tolerance.",
        "elphNumBands": "Number of lowest primitive bands used for EPC.",
        "elphWfcSource": "Wavefunction source: nscf or scf.",
        "elphWfcKPoints": (
            "Wavefunction k list: full or ibz; ibz writes the irreducible part and "
            "unfolds in memory."
        ),
        "phononSelfEnergyMethod": (
            "Phonon self-energy, lambda and alpha2F method: double-delta or finite-frequency."
        ),
        "phononSelfEnergyEtaEV": "Finite-frequency phonon self-energy broadening.",
        "electronSelfEnergyEtaEV": "Electron self-energy broadening.",
        "phononSelfEnergyDoubleDeltaSmearingEV": "Double-delta smearing value or scan.",
        "writeCartesianElph": "Write the Cartesian EPC to elph_cartesian.h5.",
        "calcElphLambda": "Mode-resolved and total lambda.",
        "calcElphAlpha2F": "Eliashberg spectral function alpha2F.",
        "alpha2FRangeTHz": "Frequency grid of alpha2F.",
        "calcElphPhononSelfEnergy": "Phonon self-energy Im Pi(q, nu).",
        "elphTemperature": "Temperature grid of the EPC properties.",
        "calcElphElectronSelfEnergy": "On-shell electron self-energy.",
        "scMuStar": "Coulomb pseudopotential mu*.",
        "scAlpha2FFile": "alpha2F input of the Tc calculation.",
        "scLambdaTotalFile": "Total lambda input of the Tc calculation.",
        "scEliashbergSourceTemperatureK": "Source temperature block of a multi-block alpha2F file.",
        "scEliashbergSourceBroadeningEV": "Source broadening block of a multi-block alpha2F file.",
        "scEliashbergPhononCutoffFactor": (
            "Matsubara cutoff in units of the RMS phonon frequency omega_2."
        ),
        "scEliashbergCoulombCutoffFactor": "Symmetric Coulomb cutoff for mu* in units of omega_2.",
        "scEliashbergMaxMatsubaraPoints": "Maximum positive Matsubara points.",
        "scEliashbergMaxIterations": "Maximum iterations per temperature.",
        "scEliashbergMixing": "Anderson/Broyden mixing damping factor of the gap iterations.",
        "scEliashbergTolerance": "Gap convergence tolerance.",
        "scEliashbergTcToleranceK": "Tc search tolerance.",
        "scEliashbergTcSearch": "Search Tc over the temperature range.",
        "scEliashbergTemperatureRangeK": (
            "Temperatures of the Eliashberg solution ('auto' is case-insensitive)."
        ),
        "verbosity": (
            "Output level: low, normal, high, or debug; high and debug print the detailed "
            "input block."
        ),
        "saveForceConstants": "Write the force constants.",
        "saveDynamicMatrix": "Write the dynamical matrices.",
        "savePhononFreq": "Write the phonon frequencies.",
        "savePhononEigvec": "Write the phonon eigenvectors.",
        "qParallel": "q-point parallel groups.",
        "kParallel": "k-point parallel groups.",
        "uvParallel": "Upper bound of U/V generation workers.",
        "maxNodeMemoryGB": (
            "Per-node physical memory cap (1 GiB = 1024^3 bytes); scheduler-independent."
        ),
        "nonDiagonalWaveCacheMB": (
            "Per-rank primitive wavefunction cache of the nondiagonal recovery."
        ),
        "nonDiagonalRotationCacheMB": "Per-rank rotation matrix cache of the nondiagonal recovery.",
        "pawProjectorCacheMB": "Per-rank PAW projector output cache.",
        "pawLeftBatchMB": "Per-rank PAW left projector batching target.",
        "gParallelHdf5TaskChunkSize": "Task chunk of the grouped /g HDF5 writes.",
        "uvHdf5WriterMaxBlocksPerChunk": "U/V HDF5 writer blocks per chunk.",
        "uvHdf5WriterMaxPackedMBPerRank": "U/V HDF5 writer packed buffer per rank.",
        "uvHdf5MatrixChunkRows": (
            "HDF5 chunk rows of the U/V matrices ('auto' and 'contiguous' are case-insensitive)."
        ),
        "supercellUvBandBlockMemoryMB": "Per-work-item memory target of the U/V row blocking.",
        "dumpPawEpcTerms": "Diagnostic dump of the PAW EPC split for about N tasks.",
    }
)
