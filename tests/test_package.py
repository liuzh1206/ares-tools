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
]


def test_version_present():
    assert ares_tools.__version__


def test_public_api_exports():
    expected = {
        "__version__",
        "AresInput",
        "EpcInput",
        "align_z",
        "build_derived_config",
        "build_init_config",
        "build_pao_config",
        "check_config",
        "fix_atoms",
        "inspect_run",
        "main",
        "read_structure",
        "render_structure",
        "supercell",
        "vacuum",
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
    assert not any(
        'extra == "plot"' in requirement or 'extra == "kpath"' in requirement
        for requirement in requirements
    )


def test_requires_python_contract():
    metadata = importlib.metadata.metadata("ares-tools")

    assert metadata["Requires-Python"] == ">=3.11"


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
