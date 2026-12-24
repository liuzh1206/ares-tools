"""ASE automatic k-point path tests."""

from __future__ import annotations

import pytest

from ares_tools.ares.kpoints import ase_auto_path
from ares_tools.ares.structures import parse_structure
from ares_tools.core.errors import InputError


def _structure(lattice):
    text = "\n".join(
        [
            "ASE path structure",
            "1.0",
            *[" ".join(str(component) for component in row) for row in lattice],
            "Si",
            "1",
            "Direct",
            "0 0 0",
        ]
    )
    return parse_structure(text)


def _labels(path):
    return [node[0] for node in path]


def test_ase_auto_path_3d_cubic_uses_first_segment_and_warns():
    nodes, warnings = ase_auto_path(_structure([[3, 0, 0], [0, 3, 0], [0, 0, 3]]))

    assert _labels(nodes) == ["G", "X", "M", "G", "R", "X"]
    assert len(warnings) == 1
    assert "disconnected segments" in warnings[0]
    assert "first segment" in warnings[0]


@pytest.mark.parametrize(
    ("lattice", "pbc", "labels", "pbc_text"),
    [
        (
            [[3, 0, 0], [-1.5, 2.598076211, 0], [0, 0, 10]],
            [1, 1, 0],
            ["G", "M", "K", "G"],
            "[1, 1, 0]",
        ),
        (
            [[3, 0, 0], [0, 3, 0], [0, 0, 10]],
            [1, 1, 0],
            ["M", "G", "X", "M"],
            "[1, 1, 0]",
        ),
        (
            [[3, 0, 0], [0, 10, 0], [0, 0, 10]],
            [1, 0, 0],
            ["G", "X"],
            "[1, 0, 0]",
        ),
    ],
)
def test_ase_auto_path_low_dimensional_pbc(lattice, pbc, labels, pbc_text):
    nodes, warnings = ase_auto_path(_structure(lattice), pbc=pbc)

    assert _labels(nodes) == labels
    assert any(pbc_text in warning for warning in warnings)


def test_ase_auto_path_does_not_split_multi_character_labels():
    nodes, warnings = ase_auto_path(_structure([[3, 0, 0], [0, 4, 0], [0.5, 0, 5]]))

    assert _labels(nodes) == ["G", "Y", "H", "C", "E", "M1", "A", "X", "H1"]
    assert any("disconnected segments" in warning for warning in warnings)


@pytest.mark.parametrize(
    "pbc",
    [
        [1, 1],
        [1, 1, 2],
        [1, 1, float("nan")],
        [0, 0, 0],
    ],
)
def test_ase_auto_path_rejects_invalid_pbc(pbc):
    with pytest.raises(InputError):
        ase_auto_path(
            _structure([[3, 0, 0], [0, 3, 0], [0, 0, 3]]),
            pbc=pbc,
        )
