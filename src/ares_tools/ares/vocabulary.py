"""ARES 词表：大写/规范小写名称、表作用域和枚举永久编号。

词表按 ARES 输入规范独立维护，不包含 ARES 源码；解析接受大写或规范小写名称、数字枚举和
true/false/1/0 布尔值，生成 ARES TOML 时一律输出大写名称、数字枚举和 true/false。
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any

from ares_tools.core.errors import InputError

__all__ = [
    "ARRAY_ENUM_PATHS",
    "BOOLEAN_PATHS",
    "ENUM_TABLES",
    "INPUT_DFT_HYBRID",
    "INPUT_DFT_LIBXC_ONLY",
    "INPUT_DFT_NAMES",
    "NAME_TABLE",
    "canonical_name",
    "emit_document",
    "enum_code",
    "enum_word",
    "normalize_document",
    "unknown_fields",
    "uppercase_name",
    "VDW_D3_RECIPE_NAMES",
    "VDW_RECIPE_CODES",
    "vdw_recipe_code",
]

NAME_TABLE: Mapping[str, tuple[tuple[str, str], ...]] = MappingProxyType(
    {
        "": (
            ("CTRL", "control"),
            ("SYS", "system"),
            ("SPEC", "species"),
            ("SYMMET", "symmetry"),
            ("ELEC", "electrons"),
            ("ION", "ions"),
            ("LATT", "cell"),
            ("ADV", "advanced"),
            ("OUT", "output"),
            ("OPT", "optics"),
            ("KPTS", "kpoints"),
            ("WAN", "wannier"),
            ("PAO", "pao"),
            ("PAR", "parallel"),
        ),
        "control": (
            ("STATS", "statistics"),
            ("CALC", "calculation"),
            ("DISKIO", "disk_io"),
            ("POTSRC", "startingpot"),
            ("RESTART", "restart_mode"),
            ("FORCES", "compute_forces"),
            ("STRESS", "compute_stress"),
            ("VERB", "verbosity"),
            ("PPDIR", "pseudo_dir"),
            ("STRUCT", "structure"),
            ("OUTDIR", "outdir"),
            ("PREFIX", "prefix"),
            ("MAXSEC", "max_seconds"),
            ("READRESTART", "read_restart"),
            ("READRHO", "read_rho"),
            ("READFMT", "read_rho_format"),
            ("READWFC", "read_wfc"),
            ("READKPTS", "read_kpoints"),
            ("READBANDS", "read_bands"),
            ("RDVERIFY", "read_verify"),
            ("RDSCOPE", "read_scope"),
            ("READSPIN", "read_rho_spin"),
            ("GRIDCHK", "grid_mismatch"),
        ),
        "control.statistics": (
            ("TIMING", "timing"),
            ("MEM", "memory"),
        ),
        "species": (
            ("LABEL", "label"),
            ("PSEUDO", "pseudo"),
            ("MAG", "starting_magnetization"),
            ("ANGLE1", "angle1_deg"),
            ("ANGLE2", "angle2_deg"),
            ("D2C6", "d2_c6_ha_bohr6"),
            ("D2RADIUS", "d2_vdw_radius_bohr"),
        ),
        "system": (
            ("MAGNET", "magnetization"),
            ("ECUT", "ecutwfc"),
            ("ERHO", "ecutrho"),
            ("OCC", "occupations"),
            ("SMEAR", "smearing"),
            ("VDW", "vdw_corr"),
            ("VDWCORR", "vdw_correction"),
            ("B_FIELD", "b_field"),
            ("NBND", "nbnd"),
            ("DFT", "input_dft"),
            ("LIBXC", "libxc"),
            ("XCBACK", "xc_backend"),
            ("NSPIN", "nspin"),
            ("NONCOLIN", "noncolin"),
            ("LSPINORB", "lspinorb"),
            ("LFORCET", "lforcet"),
            ("SPINANGLE", "starting_spin_angle"),
            ("CONSTRMAG", "constrained_magnetization"),
            ("LAMBDA", "lambda"),
            ("CHARGE", "tot_charge"),
            ("TOTMAG", "tot_magnetization"),
            ("FIXMAG", "fixed_magnetization"),
            ("DEGAUSS", "degauss"),
            ("ASSUMEISO", "assume_isolated"),
            ("D3VER", "dftd3_version"),
            ("D3BODY", "dftd3_threebody"),
            ("D3PAIRCUT", "dftd3_pair_cutoff_bohr"),
            ("D3BODYCUT", "dftd3_three_body_cutoff_bohr"),
            ("D3COORD", "dftd3_coordination_cutoff_bohr"),
            ("VDWS6", "vdw_s6"),
            ("VDWCUT", "vdw_pair_cutoff_bohr"),
            ("NR1", "nr1"),
            ("NR2", "nr2"),
            ("NR3", "nr3"),
            ("SMEARORDER", "smearing_order"),
            ("TETRA", "tetrahedron"),
            ("BOUND", "boundary"),
            ("DIPOLE", "dipole"),
            ("ESM", "esm"),
        ),
        "system.dipole": (
            ("AXIS", "axis"),
            ("CENTER", "center"),
            ("WIDTH", "width"),
        ),
        "system.esm": (
            ("ELEC", "electrode"),
            ("GAP", "gap_bohr"),
            ("ALPHA", "alpha_bohr_inv"),
            ("FIELD", "field_ha_bohr"),
            ("FIT", "fit"),
        ),
        "system.magnetization": (
            ("ATOMS", "atoms"),
            ("SPECTYPE", "species"),
            ("VALUE", "value"),
        ),
        "symmetry": (
            ("SYMM", "use_symmetry"),
            ("KALGO", "kpoint_algorithm"),
            ("TIMEREV", "time_reversal"),
            ("SYMPREC", "symprec"),
            ("SYMRHO", "symmetrize_rho"),
        ),
        "electrons": (
            ("CONV", "conv_thr"),
            ("SWFC", "startingwfc"),
            ("BETA", "mixing_beta"),
            ("MAXSCF", "electron_maxstep"),
            ("DAVDIM", "diago_david_ndim"),
            ("DAVTHR", "diago_thr_init"),
            ("MIXMODE", "mixing_mode"),
            ("NELMIN", "nelmin"),
            ("BETAMAG", "mixing_beta_mag"),
            ("MIXNDIM", "mixing_ndim"),
            ("DIAG", "diagonalization"),
            ("EXTBANDS", "extra_bands"),
            ("ATOMCAP", "atomic_starting_cap"),
            ("STRICT", "strict_accuracy"),
        ),
        "ions": (
            ("FIX", "fix"),
            ("IONDYN", "ion_dynamics"),
            ("ETOTTHR", "etot_conv_thr"),
            ("FTHR", "force_conv_thr"),
            ("NSTEP", "nstep"),
            ("BFGSUPHILL", "bfgs_allow_uphill"),
        ),
        "ions.fix": (
            ("ATOMS", "atoms"),
            ("SPECTYPE", "species"),
            ("AXES", "axes"),
        ),
        "cell": (
            ("CELLDYN", "cell_dynamics"),
            ("CELLDOF", "cell_dofree"),
            ("CTHR", "cell_conv_thr"),
            ("PRESS", "press"),
            ("CFACTOR", "cell_factor"),
        ),
        "advanced": (
            ("PRJQUAD", "projector_radial_quadrature"),
            ("PAWRAD", "paw_radial_derivative"),
            ("EWERR", "ewald_reciprocal_error_ha"),
            ("MIXPREC", "mixed_precision"),
            ("DFTU", "dftu"),
            ("EXX", "exx"),
        ),
        "advanced.mixed_precision": (
            ("MPLEVEL", "level"),
            ("MPOVERRIDE", "override"),
        ),
        "advanced.mixed_precision.override": (
            ("HPSI", "hpsi"),
            ("PRECOND", "preconditioner"),
            ("HPROJ", "projection"),
            ("HROT", "rotation"),
        ),
        "advanced.dftu": (
            ("DFTUON", "enable"),
            ("FORM", "formulation"),
            ("UTPROJ", "projector"),
            ("UHUBB", "hubbard"),
            ("V", "v"),
            ("VPAIRS", "v_pairs"),
        ),
        "advanced.dftu.hubbard": (
            ("ATOMS", "atoms"),
            ("SPECTYPE", "species"),
            ("SHELLS", "shells"),
            ("ORBITAL", "orbital"),
            ("STARTING_NS_EIGENVALUE", "starting_ns_eigenvalue"),
            ("HUBBARD_OCC", "hubbard_occ"),
            ("U", "u"),
            ("J", "j"),
        ),
        "advanced.dftu.hubbard.shells": (
            ("ORBITAL", "orbital"),
            ("STARTING_NS_EIGENVALUE", "starting_ns_eigenvalue"),
            ("HUBBARD_OCC", "hubbard_occ"),
            ("U", "u"),
            ("J", "j"),
        ),
        "advanced.exx": (
            ("ACE", "ace"),
            ("ALPHA", "alpha"),
            ("SCREEN", "screening_bohr_inv"),
            ("QGRID", "q_grid"),
            ("DIVER", "divergence"),
            ("GAMMAEXT", "gamma_extrapolation"),
            ("ECUTFOCK", "ecutfock_ha"),
            ("EXXMAXSTEP", "maxstep"),
            ("DEXXTHR", "dexx_thr_ha"),
        ),
        "advanced.exx.ace": (
            ("ACEON", "enabled"),
            ("NPROJ", "n_proj"),
            ("ACEREF", "refresh"),
        ),
        "output.electrostatic": (
            ("POTQ", "quantities"),
            ("POTFMT", "formats"),
            ("PAXIS", "planar_axis"),
            ("PWIN", "planar_window_bohr"),
            ("VREG", "vacuum_region_bohr"),
            ("PPTS", "planar_points"),
            ("VAC", "vacuum_level"),
        ),
        "output": (
            ("RESTART_OUT", "restart_container"),
            ("ELECTROSTATIC", "electrostatic"),
            ("RHOFMT", "rho_formats"),
            ("XSFPAD", "xsf_pad_border"),
            ("XSFSPIN", "xsf_spin_grids"),
            ("GNUPLOT", "plot_gnuplot"),
            ("PLOTFMT", "plot_format"),
            ("LOGVERB", "log_verbosity"),
            ("WFCPREC", "wfc_precision"),
            ("SAVESYMM", "save_symmetry"),
            ("SAVEKPTS", "save_kpoints"),
            ("SAVEWFC", "save_wfc"),
            ("SAVERHO", "save_rho"),
            ("SAVEEIG", "save_eigen"),
            ("SAVEBANDS", "save_bands"),
            ("SAVEDOS", "save_dos"),
            ("SAVEPROJ", "save_proj"),
            ("SAVEOPTICS", "save_optics"),
            ("TRAJ", "write_traj"),
            ("CHKVERIFY", "checkpoint_reverify"),
            ("DOSDE", "dos_delta_e_ev"),
            ("DOSEMIN", "dos_emin_ev"),
            ("DOSEMAX", "dos_emax_ev"),
        ),
        "optics": (
            ("OMEGAMAX", "omega_max"),
            ("NEDOS", "npoints"),
            ("CSHIFT", "broadening"),
        ),
        "pao": (
            ("PAOMOD", "pao_mode"),
            ("PAOBAS", "pao_basis"),
            ("PAOPTH", "pao_threshold"),
            ("PAOSHF", "pao_shift"),
            ("PAOOUT", "pao_output"),
            ("PAONSP", "pao_nspinor"),
            ("PAOINT", "pao_interp"),
            ("PAODSG", "pao_dos_grid"),
            ("PAOOPT", "pao_optics"),
            ("PAOTRN", "pao_transport"),
            ("PAOOGD", "pao_optics_grid"),
            ("PAOETA", "pao_optics_eta_ev"),
            ("PAOTAU", "pao_tau_fs"),
            ("PAOTMP", "pao_temperature_k"),
            ("PAOPBD", "pao_pbands"),
            ("PAOBOC", "pao_band_occ"),
            ("PAOEXT", "pao_external"),
            ("PAOEFD", "pao_efield"),
            ("PAOBFD", "pao_bfield"),
            ("PAOSOC", "pao_adhoc_soc"),
            ("PAOLAP", "pao_lambda_p_ev"),
            ("PAOLAD", "pao_lambda_d_ev"),
            ("PAOSTH", "pao_soc_theta"),
            ("PAOSPH", "pao_soc_phi"),
            ("PAOJLM", "pao_j_to_lm"),
            ("PAOADP", "pao_adaptive"),
            ("PAOALP", "pao_adaptive_alpha"),
            ("PAOFLR", "pao_adaptive_floor_ev"),
            ("PAOTOP", "pao_topology"),
            ("PAOTPM", "pao_topology_mode"),
            ("PAOTPL", "pao_topology_plane"),
            ("PAOTPG", "pao_topology_grid"),
            ("PAOTPP", "pao_topology_path"),
            ("PAOTPS", "pao_topology_search"),
            ("PAOTPN", "pao_topology_nocc"),
            ("PAOTPK", "pao_topology_k3"),
            ("PAOBND", "pao_bands"),
            ("PAODOS", "pao_dos"),
            ("PAODBL", "pao_doubling"),
            ("PAOCUT", "pao_cut"),
            ("PAOZ2P", "pao_z2pack"),
            ("PAOHK", "pao_hk"),
            ("PAOSPR", "pao_sparse"),
            ("PAOAPJ", "pao_atomic_proj"),
            ("PAOSYM", "pao_symmetrize"),
            ("PAOEMS", "pao_effective_mass"),
            ("PAOFS", "pao_fermi_surface"),
            ("PAODEN", "pao_density"),
            ("PAOIPR", "pao_ipr"),
            ("PAODOP", "pao_doping"),
            ("PAOWFN", "pao_wavefunction"),
            ("PAOKAP", "pao_kappa"),
            ("PAOHAL", "pao_hall"),
            ("PAOMOB", "pao_mobility"),
            ("PAOTRT", "pao_transport_t"),
            ("PAOTRM", "pao_transport_mu"),
            ("PAOSCT", "pao_scattering"),
            ("PAORSG", "pao_response_grid"),
            ("PAORSE", "pao_response_energy"),
            ("PAORSC", "pao_response_components"),
            ("PAORDL", "pao_response_delta"),
            ("PAODSE", "pao_dos_energy"),
            ("PAODDL", "pao_dos_delta"),
            ("PAOBCL", "pao_berry_closed"),
            ("PAOBRM", "pao_berry_method"),
            ("PAOBKM", "pao_berry_kspace_method"),
            ("PAOBRA", "pao_berry_radius"),
            ("PAOBCN", "pao_berry_center"),
            ("PAOBTS", "pao_berry_track_step"),
            ("PAOBTP", "pao_berry_track_path"),
            ("PAOBEI", "pao_berry_eigvals"),
            ("PAOBCG", "pao_berry_contin"),
            ("PAODPE", "pao_doping_energy"),
            ("PAOACB", "pao_acbn0"),
            ("PAOABI", "pao_acbn0_max_iter"),
            ("PAOABT", "pao_acbn0_tol"),
            ("PAOABM", "pao_acbn0_mixing"),
            ("PAOEAC", "pao_eacbn0"),
            ("PAOEMI", "pao_eacbn0_max_iter"),
            ("PAOETL", "pao_eacbn0_tol"),
            ("PAOEMX", "pao_eacbn0_mixing"),
            ("PAOVCT", "pao_eacbn0_v_cutoff"),
            ("PAOVIN", "pao_eacbn0_v_init"),
            ("PAOVPR", "pao_eacbn0_pairs"),
            ("PAORST", "pao_acbn0_restart"),
            ("PAORDI", "pao_acbn0_restart_dir"),
            ("PAOHCD", "pao_hubbard_card"),
            ("PAOBSP", "pao_basispath"),
            ("PAOBPR", "pao_basis_preset"),
            ("PAOBSH", "pao_basis_shells"),
            ("PAOPSO", "pao_pseudo_orbitals"),
            ("PAOSEV", "pao_shift_eta_ev"),
            ("PAOHFF", "pao_hrs_full_fft"),
            ("PAOPD", "pao_position_dipoles"),
            ("PAOPDL", "pao_position_dipole_level"),
            ("PAOPDR", "pao_position_dipole_route"),
            ("PAOPDQ", "pao_position_dipole_qmax"),
            ("PAOPDN", "pao_position_dipole_nq"),
            ("PAOPDT", "pao_position_dipole_tol"),
            ("PAOENE", "pao_optics_energy"),
            ("PAOISM", "pao_optics_intrasmear_ev"),
            ("PAODGS", "pao_optics_degauss_ev"),
            ("PAOJDK", "pao_jdos_smeartype"),
            ("PAOEMV", "pao_emissivity"),
            ("PAOCON", "pao_conductivity"),
            ("PAOCNE", "pao_conductivity_energy"),
            ("PAOCDL", "pao_conductivity_delta_ev"),
            ("PAOCCP", "pao_conductivity_components"),
            ("PAOR2", "pao_response_two_d"),
            ("PAOWR", "pao_weyl_test_rad"),
            ("PAOWS", "pao_weyl_symmetrize"),
            ("PAORS", "pao_resta"),
            ("PAORK", "pao_resta_nk"),
            ("PAORA", "pao_response_do_ac"),
            ("PAOLK", "pao_linear_response_kind"),
            ("PAOLG", "pao_linear_response_gamma_ev"),
            ("PAOLE", "pao_linear_response_energy"),
            ("PAOL2", "pao_linear_response_two_d"),
            ("PAOLT", "pao_linear_response_t_odd"),
            ("PAOLF", "pao_linear_response_full_chi2"),
            ("PAOLI", "pao_linear_response_intraband"),
            ("PAOLN", "pao_linear_response_interband"),
            ("PAOLC", "pao_linear_response_components"),
            ("PAOTE", "pao_transport_energy"),
            ("PAOEXU", "pao_external_hubbard_u"),
        ),
        "kpoints": (
            ("KMODE", "mode"),
            ("KGRID", "grid"),
            ("KSHIFT", "shift"),
            ("KGEN", "generators"),
            ("KSPACING", "spacing"),
            ("KPOINTS", "points"),
            ("NKPTS", "npoints"),
            ("KWKPATH", "path"),
        ),
        "wannier": (
            ("WMODE", "mode"),
            ("SEEDNAME", "seedname"),
            ("WSPIN", "spin"),
            ("NUMWANN", "num_wann"),
            ("WITER", "num_iter"),
            ("WTOL", "conv_tol"),
            ("WWINDOW", "conv_window"),
            ("WPRINT", "num_print_cycles"),
            ("BLOCHPH", "use_bloch_phases"),
            ("EXCBANDS", "exclude_bands"),
            ("DISWINMIN", "dis_win_min"),
            ("DISWINMAX", "dis_win_max"),
            ("DISFROZMIN", "dis_froz_min"),
            ("DISFROZMAX", "dis_froz_max"),
            ("DISNITER", "dis_num_iter"),
            ("DISMIX", "dis_mix_ratio"),
            ("BANDSPLOT", "bands_plot"),
            ("BANDSPTS", "bands_num_points"),
            ("WPROJ", "projection"),
            ("WKPATH", "kpoint_path"),
            ("WNODES", "kpoint_nodes"),
        ),
        "wannier.kpoint_path": (
            ("KFROM", "from"),
            ("KTO", "to"),
            ("LBLFROM", "label_from"),
            ("LBLTO", "label_to"),
        ),
        "wannier.projection": (
            ("ATOMS", "atoms"),
            ("SPECTYPE", "species"),
            ("ORBIT", "orbit"),
            ("ZONA", "zona"),
            ("RADIAL", "radial"),
            ("ZAXIS", "zaxis"),
            ("XAXIS", "xaxis"),
            ("SPINAXIS", "spin_axis"),
        ),
        "parallel": (
            ("NPOOL", "npool"),
            ("NBAND", "nband"),
            ("NTG", "ntg"),
            ("NDIAG", "ndiag"),
            ("NIMAGE", "nimage"),
            ("NTHREADS", "nthreads"),
            ("BANDMODE", "band_mode"),
            ("BETASTORE", "paw_beta_storage"),
            ("TOPO", "topology_policy"),
        ),
    }
)

ENUM_TABLES: Mapping[str, tuple[tuple[int, str], ...]] = MappingProxyType(
    {
        "control.calculation": (
            (0, "scf"),
            (1, "nscf"),
            (2, "bands"),
            (3, "dos"),
            (4, "pdos"),
            (5, "relax"),
            (6, "vc-relax"),
            (7, "md"),
            (10, "pao"),
            (11, "optics"),
        ),
        "control.restart_mode": (
            (0, "from-scratch"),
            (1, "restart"),
        ),
        "control.startingpot": (
            (0, "auto"),
            (1, "atomic"),
            (2, "file"),
        ),
        "control.verbosity": (
            (0, "silent"),
            (1, "default"),
            (2, "high"),
            (3, "low"),
            (4, "debug"),
        ),
        "output.log_verbosity": (
            (0, "silent"),
            (1, "default"),
            (2, "high"),
            (3, "low"),
            (4, "debug"),
        ),
        "control.statistics.timing": (
            (0, "auto"),
            (1, "off"),
            (2, "summary"),
            (3, "detailed"),
        ),
        "control.statistics.memory": (
            (0, "off"),
            (1, "process"),
            (2, "detailed"),
        ),
        "control.disk_io": (
            (0, "default"),
            (1, "low"),
            (2, "medium"),
            (3, "high"),
            (4, "none"),
        ),
        "control.read_verify": (
            (0, "full"),
            (1, "checksum"),
            (2, "none"),
        ),
        "control.read_scope": (
            (0, "full"),
            (1, "consumer"),
        ),
        "control.read_rho_spin": (
            (0, "strict"),
            (1, "total-to-both"),
        ),
        "control.grid_mismatch": (
            (0, "error"),
            (1, "fft-interpolate"),
        ),
        "control.read_rho_format": (
            (0, "xsf"),
            (1, "chgcar"),
            (2, "aresbin"),
        ),
        "output.rho_formats": (
            (0, "xsf"),
            (1, "chgcar"),
            (2, "aresbin"),
        ),
        "system.occupations": (
            (0, "fixed"),
            (1, "smearing"),
            (2, "tetrahedra"),
            (3, "from-input"),
        ),
        "system.smearing": (
            (0, "gaussian"),
            (1, "methfessel-paxton"),
            (2, "marzari-vanderbilt"),
            (3, "fermi-dirac"),
        ),
        "system.assume_isolated": (
            (0, "none"),
            (1, "makov-payne"),
            (2, "martyna-tuckerman"),
            (3, "esm"),
        ),
        "system.xc_backend": (
            (0, "builtin"),
            (1, "libxc"),
        ),
        "system.tetrahedron": (
            (0, "blochl"),
            (1, "linear"),
            (2, "optimized"),
        ),
        "system.boundary": (
            (0, "none"),
            (1, "makov-payne"),
            (2, "martyna-tuckerman"),
            (3, "esm"),
            (4, "slab-2d"),
            (5, "dipole"),
        ),
        "system.dipole.axis": (
            (0, "x"),
            (1, "y"),
            (2, "z"),
        ),
        "system.esm.electrode": (
            (0, "periodic"),
            (1, "vacuum-slab-vacuum"),
            (2, "metal-slab-metal"),
            (3, "vacuum-slab-metal"),
        ),
        "output.electrostatic.quantities": (
            (0, "hartree"),
            (1, "local"),
            (2, "electrostatic"),
            (3, "ks-total"),
        ),
        "output.electrostatic.formats": (
            (0, "xsf"),
            (1, "aresbin"),
            (2, "cube"),
        ),
        "output.electrostatic.planar_axis": (
            (0, "x"),
            (1, "y"),
            (2, "z"),
        ),
        "system.vdw_corr": (
            (0, "none"),
            (1, "grimme-d2"),
            (2, "grimme-d3"),
        ),
        "system.constrained_magnetization": (
            (0, "none"),
            (1, "atomic"),
            (2, "atomic-direction"),
            (3, "total"),
            (4, "total-direction"),
        ),
        "symmetry.kpoint_algorithm": (
            (0, "auto"),
            (1, "relaxed-auto"),
            (2, "cartesian"),
            (3, "metric"),
        ),
        "electrons.mixing_mode": (
            (0, "plain"),
            (1, "tf"),
            (2, "local-tf"),
        ),
        "electrons.diagonalization": (
            (0, "david"),
            (1, "cg"),
            (2, "ppcg"),
            (3, "paro"),
        ),
        "electrons.startingwfc": (
            (0, "atomic"),
            (1, "atomic+random"),
            (2, "random"),
            (3, "file"),
        ),
        "ions.ion_dynamics": (
            (0, "none"),
            (1, "bfgs"),
            (2, "damp"),
            (3, "verlet"),
            (4, "langevin"),
        ),
        "cell.cell_dynamics": (
            (0, "none"),
            (1, "sd"),
            (2, "damp-pr"),
            (3, "damp-w"),
            (4, "bfgs"),
        ),
        "cell.cell_dofree": (
            (0, "all"),
            (1, "x"),
            (2, "y"),
            (3, "z"),
            (4, "xy"),
            (5, "xz"),
            (6, "yz"),
            (7, "xyz"),
            (8, "shape"),
            (9, "volume"),
            (10, "2dxy"),
        ),
        "pao.pao_mode": (
            (0, "off"),
            (1, "run"),
            (2, "files"),
        ),
        "pao.pao_basis": (
            (0, "auto"),
            (1, "upf"),
            (2, "generated"),
        ),
        "pao.pao_shift": (
            (0, "projector"),
            (1, "overlap"),
            (2, "none"),
        ),
        "pao.pao_acbn0_restart": (
            (0, "off"),
            (1, "save"),
            (2, "load"),
        ),
        "pao.pao_basis_preset": (
            (0, "minimal"),
            (1, "standard"),
            (2, "extended"),
            (3, "explicit"),
        ),
        "pao.pao_pseudo_orbitals": (
            (0, "auto"),
            (1, "upf"),
            (2, "table"),
        ),
        "pao.pao_topology_mode": (
            (0, "berry"),
            (1, "chern"),
            (2, "wilson"),
            (3, "weyl"),
            (4, "spin_hall"),
            (5, "orbital_hall"),
            (6, "anomalous_hall"),
            (7, "rashba_edelstein"),
            (8, "spin_texture"),
            (9, "orbital_texture"),
            (10, "berry_phase"),
            (11, "mirror_chern"),
            (12, "z2"),
            (13, "linear_response"),
        ),
        "pao.pao_topology_plane": (
            (0, "xy"),
            (1, "yz"),
            (2, "zx"),
        ),
        "pao.pao_berry_method": (
            (0, "berry"),
            (1, "zak"),
        ),
        "pao.pao_berry_kspace_method": (
            (0, "path"),
            (1, "track"),
            (2, "circle"),
            (3, "square"),
        ),
        "pao.pao_sparse": (
            (0, "off"),
            (1, "save"),
            (2, "load"),
        ),
        "advanced.paw_radial_derivative": (
            (0, "qe"),
            (1, "adjoint"),
        ),
        "advanced.projector_radial_quadrature": (
            (0, "qe74"),
            (1, "qe75"),
        ),
        "advanced.mixed_precision.level": (
            (0, "off"),
            (1, "conservative"),
            (2, "balanced"),
            (3, "performance"),
            (4, "aggressive"),
        ),
        "advanced.mixed_precision.override.hpsi": (
            (0, "f32"),
            (1, "f64"),
        ),
        "advanced.mixed_precision.override.preconditioner": (
            (0, "f32"),
            (1, "f64"),
        ),
        "advanced.mixed_precision.override.projection": (
            (0, "f32"),
            (1, "f64"),
        ),
        "advanced.mixed_precision.override.rotation": (
            (0, "f32"),
            (1, "f64"),
        ),
        "advanced.dftu.formulation": (
            (0, "dudarev"),
            (1, "liechtenstein"),
        ),
        "advanced.dftu.projector": (
            (0, "atomic"),
            (1, "ortho-atomic"),
            (2, "pseudo"),
            (3, "wf"),
            (4, "norm-atomic"),
        ),
        "advanced.exx.divergence": (
            (0, "gygi-baldereschi"),
            (1, "none"),
            (2, "vcut-spherical"),
            (3, "vcut-ws"),
        ),
        "advanced.exx.ace.refresh": (
            (0, "every-iteration"),
            (1, "fixed"),
        ),
        "output.plot_format": (
            (0, "svg"),
            (1, "png"),
            (2, "pdf"),
        ),
        "output.wfc_precision": (
            (0, "f64"),
            (1, "f32"),
        ),
        "wannier.mode": (
            (0, "off"),
            (1, "files"),
            (2, "run"),
        ),
        "wannier.spin": (
            (0, "up"),
            (1, "down"),
            (2, "both"),
        ),
        "kpoints.mode": (
            (0, "gamma"),
            (1, "automatic"),
            (2, "spacing"),
            (3, "explicit"),
            (4, "line"),
            (5, "reduced"),
        ),
        "parallel.band_mode": (
            (0, "columns"),
            (1, "owned"),
        ),
        "parallel.paw_beta_storage": (
            (0, "expanded"),
            (1, "streamed"),
        ),
        "parallel.topology_policy": (
            (0, "auto"),
            (1, "fixed"),
        ),
    }
)

BOOLEAN_PATHS = frozenset(
    {
        "control.compute_forces",
        "control.compute_stress",
        "system.noncolin",
        "system.lspinorb",
        "system.lforcet",
        "system.starting_spin_angle",
        "system.dftd3_threebody",
        "symmetry.use_symmetry",
        "symmetry.time_reversal",
        "symmetry.symmetrize_rho",
        "electrons.atomic_starting_cap",
        "electrons.strict_accuracy",
        "ions.bfgs_allow_uphill",
        "advanced.dftu.enable",
        "output.electrostatic.vacuum_level",
        "output.save_symmetry",
        "output.save_kpoints",
        "output.save_wfc",
        "output.save_rho",
        "output.save_eigen",
        "output.save_bands",
        "output.save_dos",
        "output.save_proj",
        "output.save_optics",
        "output.write_traj",
        "output.restart_container",
        "output.checkpoint_reverify",
        "output.xsf_pad_border",
        "output.xsf_spin_grids",
        "output.plot_gnuplot",
        "advanced.exx.gamma_extrapolation",
        "advanced.exx.ace.enabled",
        "pao.pao_interp",
        "pao.pao_hrs_full_fft",
        "pao.pao_position_dipoles",
        "pao.pao_optics",
        "pao.pao_transport",
        "pao.pao_emissivity",
        "pao.pao_conductivity",
        "pao.pao_band_occ",
        "pao.pao_external",
        "pao.pao_adhoc_soc",
        "pao.pao_j_to_lm",
        "pao.pao_adaptive",
        "pao.pao_topology",
        "pao.pao_berry_closed",
        "pao.pao_berry_eigvals",
        "pao.pao_berry_contin",
        "pao.pao_bands",
        "pao.pao_dos",
        "pao.pao_z2pack",
        "pao.pao_hk",
        "pao.pao_symmetrize",
        "pao.pao_effective_mass",
        "pao.pao_density",
        "pao.pao_ipr",
        "pao.pao_kappa",
        "pao.pao_hall",
        "pao.pao_mobility",
        "pao.pao_response_two_d",
        "pao.pao_response_do_ac",
        "pao.pao_linear_response_two_d",
        "pao.pao_linear_response_t_odd",
        "pao.pao_linear_response_full_chi2",
        "pao.pao_linear_response_intraband",
        "pao.pao_linear_response_interband",
        "pao.pao_weyl_symmetrize",
        "pao.pao_resta",
        "pao.pao_acbn0",
        "pao.pao_eacbn0",
        "pao.pao_hubbard_card",
        "wannier.use_bloch_phases",
        "wannier.bands_plot",
    }
)

ARRAY_ENUM_PATHS = frozenset(
    {
        "output.rho_formats",
        "output.electrostatic.quantities",
        "output.electrostatic.formats",
    }
)

# Historical spellings are deliberately unrecognized as supported input. They are
# retained only to produce a clear diagnostic instead of a vague unknown-field report.
_HISTORICAL_NAMES: Mapping[str, Mapping[str, str]] = MappingProxyType(
    {
        "system": MappingProxyType(
            {
                "B_field": "b_field",
                "SMEARW": "degauss",
                "WIDTH": "degauss",
                "FILL": "occupations",
                "KERNEL": "smearing",
                "MPORDER": "smearing_order",
            }
        ),
        "kpoints": MappingProxyType({"KPATH": "path"}),
    }
)

_VDW_LEGACY_STRINGS = frozenset({"none", "dft-d", "grimme-d2", "dft-d3", "grimme-d3"})
_VDW_RECIPE_WORDS = frozenset(
    {
        "none",
        "d2",
        "grimmed2",
        "dftd",
        "d3zero",
        "d3zeroatm",
        "d3bj",
        "d3bjatm",
        "d3mzero",
        "d3mzeroatm",
        "d3mbj",
        "d3mbjatm",
        "d3z",
        "d3za",
        "d3bja",
        "d3mz",
        "d3mza",
        "d3mbja",
    }
)

VDW_RECIPE_CODES: Mapping[str, int] = MappingProxyType(
    {
        "none": 0,
        "d2": 1,
        "d3-zero": 2,
        "d3-zero-atm": 3,
        "d3-bj": 4,
        "d3-bj-atm": 5,
        "d3m-zero": 6,
        "d3m-zero-atm": 7,
        "d3m-bj": 8,
        "d3m-bj-atm": 9,
    }
)
VDW_D3_RECIPE_NAMES = tuple(name for name, code in VDW_RECIPE_CODES.items() if code != 1)
INPUT_DFT_LIBXC_ONLY = ("scan", "r2scan")
INPUT_DFT_HYBRID = ("pbe0", "hse06", "b3lyp")

_INPUT_DFT_NAMES = MappingProxyType(
    {
        "": "",
        "pbe": "pbe",
        "pbe0": "pbe0",
        "hse": "hse06",
        "hse06": "hse06",
        "b3lyp": "b3lyp",
        "lda": "lda",
        "pz": "lda",
        "sla": "lda",
        "scan": "scan",
        "r2scan": "r2scan",
    }
)
INPUT_DFT_NAMES = tuple(dict.fromkeys(_INPUT_DFT_NAMES.values()))
INPUT_DFT_NAMES = tuple(name for name in INPUT_DFT_NAMES if name)

_INPUT_DFT_BUILTIN_CODES = MappingProxyType({1: "pbe", 2: "pbe0"})
_INPUT_DFT_LIBXC_CODES = MappingProxyType({402: "b3lyp", 406: "pbe0", 428: "hse06"})
_INPUT_DFT_LIBXC_PAIRS = MappingProxyType(
    {(101, 130): "pbe", (263, 267): "scan", (497, 498): "r2scan"}
)
_INPUT_DFT_EMIT_BUILTIN = MappingProxyType({"pbe": 1, "pbe0": 2})
_INPUT_DFT_EMIT_LIBXC = MappingProxyType(
    {
        "pbe": (101, 130),
        "pbe0": 406,
        "hse06": 428,
        "b3lyp": 402,
        "scan": (263, 267),
        "r2scan": (497, 498),
    }
)

_SCOPE_NAMES = frozenset(NAME_TABLE)
_UPPER_TO_CANON = {scope: dict(pairs) for scope, pairs in NAME_TABLE.items()}
_CANON_TO_UPPER = {
    scope: {canonical: upper for upper, canonical in pairs} for scope, pairs in NAME_TABLE.items()
}
_NAME_SCOPES: dict[str, set[str]] = {}
_CASE_CANDIDATES: dict[str, dict[str, set[str]]] = {}
for _scope, _pairs in NAME_TABLE.items():
    _candidates: dict[str, set[str]] = {}
    for _upper, _canonical in _pairs:
        for _name in (_upper, _canonical):
            _NAME_SCOPES.setdefault(_name, set()).add(_scope)
            _candidates.setdefault(_name.lower(), set()).add(_name)
    _CASE_CANDIDATES[_scope] = _candidates

_HISTORICAL_ANY: dict[str, tuple[str, str]] = {}
for _scope, _entries in _HISTORICAL_NAMES.items():
    for _name, _target in _entries.items():
        _HISTORICAL_ANY.setdefault(_name, (_scope, _target))

_ENUM_CODE_BY_WORD = {
    path: {word: code for code, word in pairs} for path, pairs in ENUM_TABLES.items()
}
_ENUM_WORD_BY_CODE = {
    path: {code: word for code, word in pairs} for path, pairs in ENUM_TABLES.items()
}


def _join_path(prefix: str, name: str) -> str:
    return f"{prefix}.{name}" if prefix else name


def _field_path(scope: str, key: str) -> str:
    return _join_path(scope, key)


def _child_scope(scope: str, canonical: str) -> str:
    return _join_path(scope, canonical)


def _display_scope(scope: str) -> str:
    return f"scope {scope!r}" if scope else "the root table"


def _is_table_array(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, Mapping) for item in value)


def _is_new_vdw_value(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return 3 <= value <= 9
    if isinstance(value, str):
        if value in _VDW_LEGACY_STRINGS:
            return False
        word = value.lower().replace("-", "").replace("_", "")
        return word in _VDW_RECIPE_WORDS
    return False


def _historical_hint(scope: str, target: str) -> str:
    upper = _CANON_TO_UPPER[scope][target]
    return f"use {upper!r} or {target!r}"


def _resolve_name(scope: str, name: str, value: Any, field_path: str) -> str | None:
    upper_map = _UPPER_TO_CANON[scope]
    canonical = upper_map.get(name)
    if canonical is not None:
        if scope == "system" and name == "VDW" and _is_new_vdw_value(value):
            return "vdw_correction"
        return canonical
    if name in _CANON_TO_UPPER[scope]:
        return name

    historical = _HISTORICAL_NAMES.get(scope, {}).get(name)
    if historical is not None:
        raise InputError(
            f"unsupported historical spelling {name!r} at {field_path!r}",
            hint=_historical_hint(scope, historical),
        )

    candidates = _CASE_CANDIDATES[scope].get(name.lower())
    if candidates:
        options = " or ".join(repr(candidate) for candidate in sorted(candidates))
        raise InputError(
            f"unsupported spelling {name!r} at {field_path!r}",
            hint=f"use {options}",
        )

    other_historical = _HISTORICAL_ANY.get(name)
    if other_historical is not None:
        historical_scope, historical_target = other_historical
        raise InputError(
            f"unsupported historical spelling {name!r} at {field_path!r}",
            hint=_historical_hint(historical_scope, historical_target),
        )

    scopes = _NAME_SCOPES.get(name)
    if scopes:
        where = ", ".join(repr(item) for item in sorted(scopes))
        raise InputError(
            f"{name!r} is not valid in {_display_scope(scope)} at {field_path!r}",
            hint=f"valid scope(s): {where}",
        )
    return None


def _normalize_table(table: Mapping[str, Any], scope: str, path: str) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    seen: dict[str, str] = {}
    for raw_key, value in table.items():
        if not isinstance(raw_key, str):
            raise InputError("TOML keys must be strings")
        field_path = _join_path(path, raw_key)
        canonical = _resolve_name(scope, raw_key, value, field_path)
        if canonical is None:
            normalized[raw_key] = copy.deepcopy(value)
            continue
        if canonical in seen:
            raise InputError(
                f"conflicting keys {seen[canonical]!r} and {raw_key!r} both name "
                f"{canonical!r} in {_display_scope(scope)}",
                hint="keep only one spelling; generated output uses the uppercase name",
            )
        seen[canonical] = raw_key
        child_scope = _child_scope(scope, canonical)
        if child_scope in _SCOPE_NAMES:
            if isinstance(value, Mapping):
                normalized[canonical] = _normalize_table(value, child_scope, field_path)
                continue
            if _is_table_array(value):
                normalized[canonical] = [
                    _normalize_table(item, child_scope, f"{field_path}[{index}]")
                    for index, item in enumerate(value)
                ]
                continue
        normalized[canonical] = (
            copy.deepcopy(value) if isinstance(value, (Mapping, list)) else value
        )
    return normalized


def _allowed_codes(path: str) -> str:
    pairs = ENUM_TABLES[path]
    return "allowed codes: " + ", ".join(f"{code}={word}" for code, word in pairs)


def _normalize_enum(path: str, value: Any, field_path: str) -> str:
    by_word = _ENUM_CODE_BY_WORD[path]
    if isinstance(value, str):
        if value in by_word:
            return value
        raise InputError(
            f"unknown enum value {value!r} at {field_path!r}",
            hint=_allowed_codes(path),
        )
    if isinstance(value, bool) or not isinstance(value, int):
        raise InputError(
            f"enum value at {field_path!r} must be an enum word or numeric code, got {value!r}",
            hint=_allowed_codes(path),
        )
    word = _ENUM_WORD_BY_CODE[path].get(value)
    if word is None:
        raise InputError(
            f"unknown code {value!r} for {path!r} at {field_path!r}",
            hint=_allowed_codes(path),
        )
    return word


def _normalize_enum_array(path: str, value: Any, field_path: str) -> list[str]:
    if not isinstance(value, list):
        raise InputError(
            f"array enum at {field_path!r} must be an array of enum words or numeric codes",
            hint=_allowed_codes(path),
        )
    return [
        _normalize_enum(path, item, f"{field_path}[{index}]") for index, item in enumerate(value)
    ]


def _normalize_bool(path: str, value: Any, field_path: str) -> bool:
    del path
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    raise InputError(f"boolean value at {field_path!r} must be true, false, 1 or 0, got {value!r}")


def _normalize_scalar(scope: str, key: str, value: Any, field_path: str) -> Any:
    full_path = _field_path(scope, key)
    if full_path in ARRAY_ENUM_PATHS:
        return _normalize_enum_array(full_path, value, field_path)
    if full_path in _ENUM_CODE_BY_WORD:
        return _normalize_enum(full_path, value, field_path)
    if full_path in BOOLEAN_PATHS:
        return _normalize_bool(full_path, value, field_path)
    return value


def _resolve_input_dft_id(code: int, backend: str, field_path: str) -> str:
    if backend == "libxc":
        if code in _INPUT_DFT_LIBXC_CODES:
            return _INPUT_DFT_LIBXC_CODES[code]
        if code in _INPUT_DFT_BUILTIN_CODES:
            raise InputError(
                f"input_dft code {code} at {field_path!r} is a builtin code, "
                "but xc_backend is libxc",
                hint="use 1/2 for builtin or set XCBACK = 1 for libxc",
            )
        raise InputError(
            f"unsupported libxc input_dft code {code} at {field_path!r}",
            hint="supported libxc codes: 402=b3lyp, 406=pbe0, 428=hse06; "
            "pairs [101, 130]=pbe, [263, 267]=scan, [497, 498]=r2scan",
        )
    if code in _INPUT_DFT_BUILTIN_CODES:
        return _INPUT_DFT_BUILTIN_CODES[code]
    if code in _INPUT_DFT_LIBXC_CODES:
        raise InputError(
            f"input_dft code {code} at {field_path!r} is a libxc code, but xc_backend is builtin",
            hint="set XCBACK = 1 (or LIBXC = true)",
        )
    raise InputError(
        f"unsupported builtin input_dft code {code} at {field_path!r}",
        hint="supported builtin codes: 1=pbe, 2=pbe0",
    )


def _resolve_input_dft_pair(items: Any, backend: str, field_path: str) -> str:
    if backend != "libxc":
        raise InputError(
            f"input_dft pair at {field_path!r} requires the libxc backend",
            hint="set XCBACK = 1 (or LIBXC = true)",
        )
    if not isinstance(items, list) or len(items) != 2:
        raise InputError(f"input_dft pair at {field_path!r} must contain exactly two integers")
    pair = tuple(items)
    if any(isinstance(item, bool) or not isinstance(item, int) for item in pair):
        raise InputError(f"input_dft pair at {field_path!r} must contain exactly two integers")
    name = _INPUT_DFT_LIBXC_PAIRS.get(pair)
    if name is None:
        raise InputError(
            f"unsupported libxc input_dft pair {list(pair)!r} at {field_path!r}",
            hint="supported pairs: [101, 130]=pbe, [263, 267]=scan, [497, 498]=r2scan",
        )
    return name


def _normalize_input_dft(value: Any, backend: str, field_path: str) -> str:
    if isinstance(value, bool):
        raise InputError(
            f"input_dft at {field_path!r} must be a name, integer code, "
            "or [exchange, correlation] pair"
        )
    if isinstance(value, int):
        return _resolve_input_dft_id(value, backend, field_path)
    if isinstance(value, list):
        return _resolve_input_dft_pair(value, backend, field_path)
    if isinstance(value, str):
        word = value.strip().lower()
        if word in _INPUT_DFT_NAMES:
            return _INPUT_DFT_NAMES[word]
        raise InputError(
            f"unknown input_dft name {value!r} at {field_path!r}",
            hint="supported names: pbe, pbe0, hse/hse06, b3lyp, lda/pz/sla, scan, r2scan",
        )
    raise InputError(
        f"input_dft at {field_path!r} must be a name, integer code, or [exchange, correlation] pair"
    )


def _normalize_values(table: Mapping[str, Any], scope: str, path: str) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    backend = "builtin"
    xc_present = False
    if scope == "system":
        xc_present = "xc_backend" in table
        xc_word = None
        if xc_present:
            xc_word = _normalize_enum(
                "system.xc_backend",
                table["xc_backend"],
                _join_path(path, "xc_backend"),
            )
        libxc_present = "libxc" in table
        libxc_word = None
        if libxc_present:
            libxc_flag = _normalize_bool(
                "system.libxc",
                table["libxc"],
                _join_path(path, "libxc"),
            )
            libxc_word = "libxc" if libxc_flag else "builtin"
        if xc_present and libxc_present and xc_word != libxc_word:
            raise InputError(
                "system.xc_backend conflicts with system.libxc",
                hint="set only one backend selector, or make both agree",
            )
        if xc_word is not None:
            backend = xc_word
        elif libxc_word is not None:
            backend = libxc_word

    for key, value in table.items():
        if key not in _CANON_TO_UPPER[scope]:
            normalized[key] = copy.deepcopy(value)
            continue
        field_path = _join_path(path, key)
        if scope == "system":
            if key == "xc_backend":
                normalized["xc_backend"] = backend
                continue
            if key == "libxc":
                if not xc_present:
                    normalized["xc_backend"] = backend
                continue
            if key == "input_dft":
                normalized[key] = _normalize_input_dft(value, backend, field_path)
                continue
        child_scope = _child_scope(scope, key)
        if child_scope in _SCOPE_NAMES:
            if isinstance(value, Mapping):
                normalized[key] = _normalize_values(value, child_scope, field_path)
                continue
            if _is_table_array(value):
                normalized[key] = [
                    _normalize_values(item, child_scope, f"{field_path}[{index}]")
                    for index, item in enumerate(value)
                ]
                continue
        normalized[key] = _normalize_scalar(scope, key, value, field_path)
    return normalized


def normalize_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Parse a TOML table into the internal canonical vocabulary model."""
    if not isinstance(document, Mapping):
        raise InputError("configuration document must be a mapping")
    structured = _normalize_table(document, "", "")
    return _normalize_values(structured, "", "")


def _emit_enum(path: str, value: Any, field_path: str) -> int:
    if isinstance(value, str):
        code = _ENUM_CODE_BY_WORD[path].get(value)
        if code is None:
            raise InputError(
                f"unknown internal enum value {value!r} for {path!r} at {field_path!r}",
                hint=_allowed_codes(path),
            )
        return code
    if isinstance(value, bool) or not isinstance(value, int):
        raise InputError(
            f"internal enum value at {field_path!r} must be a canonical word or numeric code",
            hint=_allowed_codes(path),
        )
    if value not in _ENUM_WORD_BY_CODE[path]:
        raise InputError(
            f"unknown code {value!r} for {path!r} at {field_path!r}",
            hint=_allowed_codes(path),
        )
    return value


def _emit_enum_array(path: str, value: Any, field_path: str) -> list[int]:
    if not isinstance(value, (list, tuple)):
        raise InputError(
            f"internal array enum at {field_path!r} must be a sequence",
            hint=_allowed_codes(path),
        )
    return [_emit_enum(path, item, f"{field_path}[{index}]") for index, item in enumerate(value)]


def _emit_bool(path: str, value: Any, field_path: str) -> bool:
    del path
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    raise InputError(f"internal boolean at {field_path!r} must be true or false")


def _internal_enum_word(path: str, value: Any, field_path: str) -> str:
    if isinstance(value, str):
        if value in _ENUM_CODE_BY_WORD[path]:
            return value
        raise InputError(
            f"unknown internal enum value {value!r} for {path!r} at {field_path!r}",
            hint=_allowed_codes(path),
        )
    if isinstance(value, bool) or not isinstance(value, int):
        raise InputError(
            f"internal enum value at {field_path!r} must be a canonical word or numeric code",
            hint=_allowed_codes(path),
        )
    word = _ENUM_WORD_BY_CODE[path].get(value)
    if word is None:
        raise InputError(
            f"unknown code {value!r} for {path!r} at {field_path!r}",
            hint=_allowed_codes(path),
        )
    return word


def _emit_input_dft(value: Any, backend: str, field_path: str) -> Any:
    if not isinstance(value, str):
        raise InputError(
            f"internal input_dft at {field_path!r} must be a canonical name",
            hint="normalize the document before emitting it",
        )
    word = value.strip().lower()
    canonical = _INPUT_DFT_NAMES.get(word)
    if canonical is None:
        raise InputError(f"unknown internal input_dft name {value!r} at {field_path!r}")
    if backend == "libxc":
        mapped = _INPUT_DFT_EMIT_LIBXC.get(canonical)
        if isinstance(mapped, tuple):
            return list(mapped)
        if mapped is not None:
            return mapped
        return canonical
    mapped = _INPUT_DFT_EMIT_BUILTIN.get(canonical)
    if mapped is not None:
        return mapped
    return canonical


def _emit_scalar(scope: str, key: str, value: Any, field_path: str) -> Any:
    full_path = _field_path(scope, key)
    if full_path in ARRAY_ENUM_PATHS:
        return _emit_enum_array(full_path, value, field_path)
    if full_path in _ENUM_CODE_BY_WORD:
        return _emit_enum(full_path, value, field_path)
    if full_path in BOOLEAN_PATHS:
        return _emit_bool(full_path, value, field_path)
    return value


def _emit_table(table: Mapping[str, Any], scope: str, path: str) -> dict[str, Any]:
    emitted: dict[str, Any] = {}
    backend = "builtin"
    xc_present = False
    if scope == "system":
        xc_present = "xc_backend" in table
        xc_word = None
        if xc_present:
            xc_word = _internal_enum_word(
                "system.xc_backend",
                table["xc_backend"],
                _join_path(path, "xc_backend"),
            )
        libxc_present = "libxc" in table
        libxc_word = None
        if libxc_present:
            libxc_flag = _emit_bool(
                "system.libxc",
                table["libxc"],
                _join_path(path, "libxc"),
            )
            libxc_word = "libxc" if libxc_flag else "builtin"
        if xc_present and libxc_present and xc_word != libxc_word:
            raise InputError(
                "system.xc_backend conflicts with system.libxc",
                hint="set only one backend selector, or make both agree",
            )
        if xc_word is not None:
            backend = xc_word
        elif libxc_word is not None:
            backend = libxc_word

    for key, value in table.items():
        if key not in _CANON_TO_UPPER[scope]:
            emitted[key] = copy.deepcopy(value)
            continue
        field_path = _join_path(path, key)
        output_key = _CANON_TO_UPPER[scope][key]
        if scope == "system" and key == "xc_backend":
            emitted[output_key] = _emit_enum("system.xc_backend", value, field_path)
            continue
        if scope == "system" and key == "libxc":
            if not xc_present:
                emitted["XCBACK"] = 1 if backend == "libxc" else 0
            continue
        if scope == "system" and key == "input_dft":
            emitted[output_key] = _emit_input_dft(value, backend, field_path)
            continue
        child_scope = _child_scope(scope, key)
        if child_scope in _SCOPE_NAMES:
            if isinstance(value, Mapping):
                emitted[output_key] = _emit_table(value, child_scope, field_path)
                continue
            if _is_table_array(value):
                emitted[output_key] = [
                    _emit_table(item, child_scope, f"{field_path}[{index}]")
                    for index, item in enumerate(value)
                ]
                continue
        emitted[output_key] = _emit_scalar(scope, key, value, field_path)
    return emitted


def emit_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Convert an internal canonical table to ARES TOML output form."""
    if not isinstance(document, Mapping):
        raise InputError("configuration document must be a mapping")
    return _emit_table(document, "", "")


def canonical_name(scope: str, name: str) -> str:
    """Resolve an ARES uppercase or canonical lowercase name to its internal name."""
    if scope not in _SCOPE_NAMES:
        raise InputError(f"unknown vocabulary scope {scope!r}")
    if not isinstance(name, str):
        raise InputError("field name must be a string")
    field_path = _join_path(scope, name)
    canonical = _resolve_name(scope, name, None, field_path)
    if canonical is None:
        raise InputError(f"unknown ARES input name {name!r} in {_display_scope(scope)}")
    return canonical


def uppercase_name(scope: str, canonical: str) -> str:
    """Return the official uppercase name for an internal canonical name."""
    if scope not in _SCOPE_NAMES:
        raise InputError(f"unknown vocabulary scope {scope!r}")
    if not isinstance(canonical, str):
        raise InputError("canonical name must be a string")
    upper = _CANON_TO_UPPER[scope].get(canonical)
    if upper is None:
        raise InputError(f"unknown canonical name {canonical!r} in {_display_scope(scope)}")
    return upper


def vdw_recipe_code(name: str) -> int:
    """Return the permanent numeric code for a modern vdW recipe name."""

    if not isinstance(name, str):
        raise InputError("vdW recipe name must be a string")
    key = name.strip().lower().replace("_", "-")
    code = VDW_RECIPE_CODES.get(key)
    if code is None:
        raise InputError(
            f"unknown vdW recipe {name!r}",
            hint="supported recipes: " + ", ".join(VDW_RECIPE_CODES),
        )
    return code


def _enum_key(path: str | Sequence[str]) -> str:
    if isinstance(path, str):
        key = path
    elif isinstance(path, Sequence):
        parts = list(path)
        if not all(isinstance(part, str) for part in parts):
            raise InputError("enum path parts must be strings")
        key = ".".join(parts)
    else:
        raise InputError("enum path must be a dotted string or a sequence of names")
    if key not in ENUM_TABLES:
        raise InputError(f"unknown enum key {key!r}")
    return key


def enum_code(path: str | Sequence[str], word: str) -> int:
    """Convert an internal canonical enum word to its numeric code."""
    key = _enum_key(path)
    if not isinstance(word, str):
        raise InputError("enum word must be a string")
    code = _ENUM_CODE_BY_WORD[key].get(word)
    if code is None:
        raise InputError(
            f"unknown enum word {word!r} for {key!r}",
            hint=_allowed_codes(key),
        )
    return code


def enum_word(path: str | Sequence[str], code: int) -> str:
    """Convert a numeric enum code to its internal canonical word."""
    key = _enum_key(path)
    if isinstance(code, bool) or not isinstance(code, int):
        raise InputError("enum code must be an integer")
    word = _ENUM_WORD_BY_CODE[key].get(code)
    if word is None:
        raise InputError(
            f"unknown code {code!r} for {key!r}",
            hint=_allowed_codes(key),
        )
    return word


def _known_canonical(scope: str, name: str) -> str | None:
    upper_map = _UPPER_TO_CANON[scope]
    if name in upper_map:
        return upper_map[name]
    if name in _CANON_TO_UPPER[scope]:
        return name
    return None


def _collect_unknown(
    table: Mapping[str, Any],
    scope: str,
    path: str,
    result: list[str],
) -> None:
    for key, value in table.items():
        if not isinstance(key, str):
            result.append(f"{path}.{key}" if path else str(key))
            continue
        field_path = _join_path(path, key)
        canonical = _known_canonical(scope, key)
        if canonical is None:
            result.append(field_path)
            continue
        child_scope = _child_scope(scope, canonical)
        if child_scope not in _SCOPE_NAMES:
            continue
        if isinstance(value, Mapping):
            _collect_unknown(value, child_scope, field_path, result)
        elif _is_table_array(value):
            for index, item in enumerate(value):
                _collect_unknown(
                    item,
                    child_scope,
                    f"{field_path}[{index}]",
                    result,
                )


def unknown_fields(document: Mapping[str, Any]) -> list[str]:
    """Return paths of fields that are not present in the current name table."""
    if not isinstance(document, Mapping):
        raise InputError("configuration document must be a mapping")
    result: list[str] = []
    _collect_unknown(document, "", "", result)
    return result
