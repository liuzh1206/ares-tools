"""包骨架 smoke test。"""

import importlib
import importlib.metadata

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
    "ares_tools.ares.kpoints",
    "ares_tools.ares.structures",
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


def test_installed_version_matches_package():
    assert importlib.metadata.version("ares-tools") == ares_tools.__version__


def test_modules_importable():
    for name in MODULES:
        importlib.import_module(name)
