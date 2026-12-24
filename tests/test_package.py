"""包骨架 smoke test。"""

import importlib
import importlib.metadata

import ares_tools

MODULES = [
    "ares_tools.cli",
    "ares_tools.errors",
    "ares_tools.config",
    "ares_tools.kpoints",
    "ares_tools.structures",
    "ares_tools.vocabulary",
    "ares_tools.artifacts",
    "ares_tools.bands",
    "ares_tools.dos",
    "ares_tools.optics",
    "ares_tools.plotting",
    "ares_tools.schemas",
]


def test_version_present():
    assert ares_tools.__version__


def test_installed_version_matches_package():
    assert importlib.metadata.version("ares-tools") == ares_tools.__version__


def test_modules_importable():
    for name in MODULES:
        importlib.import_module(name)
