"""包骨架 smoke test。"""

import importlib
import importlib.metadata
import subprocess
import sys

import ares_tools

MODULES = [
    "ares_tools.cli",
    "ares_tools.cli.main",
    "ares_tools.cli.menu",
    "ares_tools.core",
    "ares_tools.core.errors",
    "ares_tools.core.fs",
    "ares_tools.core.schemas",
    "ares_tools.core.export",
    "ares_tools.ares",
    "ares_tools.ares.config",
    "ares_tools.ares.input",
    "ares_tools.ares.kpoints",
    "ares_tools.ares.structures",
    "ares_tools.ares.structure_edit",
    "ares_tools.ares.vocabulary",
    "ares_tools.ares.artifacts",
    "ares_tools.results",
    "ares_tools.results._common",
    "ares_tools.results.bands",
    "ares_tools.results.dos",
    "ares_tools.results.optics",
    "ares_tools.plotting",
    "ares_tools.plotting._common",
    "ares_tools.plotting.bands",
    "ares_tools.plotting.dos",
    "ares_tools.plotting.optics",
    "ares_tools.plotting.pao",
]


def test_version_present():
    assert ares_tools.__version__


def test_public_api_exports():
    expected = {
        "__version__",
        "AresInput",
        "AresRun",
        "ColumnSpec",
        "Dataset",
        "EPC_FIXED_FILES",
        "EPC_KIND_ARTIFACTS",
        "EPC_PLOT_KINDS",
        "EpcInput",
        "KPOINT_MODES",
        "PAO_ALL_PLOT_KINDS",
        "PAO_KIND_ARTIFACTS",
        "PAO_PARAMETERIZED_PLOT_KINDS",
        "align_z",
        "apply_fragment",
        "ase_auto_path",
        "bands_to_dataset",
        "bands_to_wide_dataset",
        "build_fragment",
        "build_derived_config",
        "build_init_config",
        "build_pao_config",
        "check_config",
        "derive_config",
        "detect_epc_kind",
        "detect_pao_plot_kind",
        "dos_to_dataset",
        "dos_to_wide_dataset",
        "filter_bands",
        "fix_atoms",
        "generate_pao_config",
        "inspect_payload",
        "inspect_run",
        "main",
        "optics_to_dataset",
        "parameterized_cond_targets",
        "parameterized_linresp_targets",
        "plot_alpha2f",
        "plot_bands",
        "plot_dos",
        "plot_epc_table",
        "plot_optics",
        "plot_pao_bands",
        "plot_pao_dos",
        "plot_pao_eps",
        "plot_pao_parameterized",
        "plot_pao_table",
        "plot_phonon_dos",
        "plot_phonon_spectrum",
        "plot_phonon_thermal",
        "parse_explicit_points",
        "parse_generators",
        "parse_manual_path",
        "read_alpha2f",
        "read_bands",
        "read_dos",
        "read_epc_dataset",
        "read_epc_table",
        "read_optics",
        "read_pao_dataset",
        "read_pao_eps",
        "read_pao_table",
        "read_pdos",
        "read_phonon_dos",
        "read_phonon_spectrum",
        "read_phonon_thermal",
        "read_explicit_points",
        "read_manual_path",
        "read_structure",
        "ResultReader",
        "render_dataset",
        "render_fragment",
        "render_structure",
        "resolve_data_source",
        "resolve_result_root",
        "run_menu",
        "supercell",
        "vacuum",
        "write_init_config",
        "write_structure",
    }
    assert set(ares_tools.__all__) == expected
    for name in expected:
        assert hasattr(ares_tools, name)


def test_public_main_returns_cli_exit_code(capsys):
    assert ares_tools.main(["--version"]) == 0
    assert "arestools" in capsys.readouterr().out


def test_installed_version_matches_package():
    assert importlib.metadata.version("ares-tools") == ares_tools.__version__


def test_runtime_dependencies_include_ase_and_matplotlib():
    requirements = importlib.metadata.requires("ares-tools") or []
    names = {
        requirement.split(";")[0].split(">")[0].split("=")[0].strip()
        for requirement in requirements
    }
    assert {"ase", "matplotlib", "numpy", "toml"}.issubset(names)
    assert {
        "ase>=3.24",
        "matplotlib>=3.8.4",
        "numpy>=1.26.4",
        "toml>=0.10.2",
    }.issubset(requirements)
    assert not any(
        'extra == "plot"' in requirement or 'extra == "kpath"' in requirement
        for requirement in requirements
    )


def test_requires_python_contract():
    metadata = importlib.metadata.metadata("ares-tools")

    assert metadata["Requires-Python"] == ">=3.10"


def test_console_script_entry_point():
    scripts = importlib.metadata.entry_points(group="console_scripts")
    matches = [entry for entry in scripts if entry.name == "arestools"]

    assert len(matches) == 1
    assert matches[0].value == "ares_tools.cli:main"


def test_modules_importable():
    for name in MODULES:
        importlib.import_module(name)


def test_cli_import_does_not_load_heavy_backends():
    code = (
        "import sys\n"
        "import ares_tools.cli.main\n"
        "loaded = {'ase', 'matplotlib', 'scipy'} & set(sys.modules)\n"
        "assert not loaded, sorted(loaded)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_package_import_does_not_load_heavy_backends():
    code = (
        "import sys\n"
        "import ares_tools\n"
        "loaded = {'ase', 'matplotlib', 'scipy'} & set(sys.modules)\n"
        "assert not loaded, sorted(loaded)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
