"""Explicit k-point fragment tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import toml

from ares_tools.ares import config, kpoints
from ares_tools.core.errors import FileIOError, InputError


def _fragment(mode: str, **options):
    return toml.loads(kpoints.render_fragment(kpoints.build_fragment(mode, **options)))["KPTS"]


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_gamma_fragment_is_minimal():
    text = kpoints.render_fragment(kpoints.build_fragment("gamma"))

    assert toml.loads(text) == {"KPTS": {"KMODE": 0}}
    assert text.startswith("[KPTS]\n")


def test_automatic_fragment_fields_and_shift():
    fragment = _fragment("automatic", grid=[2, 2, 2], shift=[0, 1, 0])

    assert fragment == {
        "KMODE": 1,
        "KGRID": [2, 2, 2],
        "KSHIFT": [0, 1, 0],
    }


def test_spacing_fragment_fields():
    assert _fragment("spacing", spacing=0.2) == {
        "KMODE": 2,
        "KSPACING": 0.2,
    }


def test_reduced_fragment_fields():
    generators = kpoints.parse_generators("0,0.125,0.125;0.125,0,0.125;0.125,0.125,0")

    fragment = _fragment("reduced", generators=generators, shift=[0.25, 0, 0.5])

    assert fragment == {
        "KMODE": 5,
        "KGEN": [[0.0, 0.125, 0.125], [0.125, 0.0, 0.125], [0.125, 0.125, 0.0]],
        "KSHIFT": [0.25, 0.0, 0.5],
    }


def test_explicit_fragment_does_not_normalize_weights():
    fragment = _fragment(
        "explicit",
        points=[[0.0, 0.0, 0.0, 0.25], [0.5, 0.0, 0.0, 0.75]],
    )

    assert fragment == {
        "KMODE": 3,
        "KPOINTS": [[0.0, 0.0, 0.0, 0.25], [0.5, 0.0, 0.0, 0.75]],
    }


def test_line_fragment_preserves_labels_and_missing_labels(tmp_path):
    path = kpoints.parse_manual_path("G:0,0,0;X:0.5,0,0;0.5,0.5,0")

    fragment = tmp_path / "line.toml"
    fragment.write_text(
        kpoints.render_fragment(kpoints.build_fragment("line", npoints=20, path=path)),
        encoding="utf-8",
    )

    assert config.load(fragment)["kpoints"] == {
        "mode": "line",
        "npoints": 20,
        "path": [
            ["G", 0.0, 0.0, 0.0],
            ["X", 0.5, 0.0, 0.0],
            [0.5, 0.5, 0.0],
        ],
    }


@pytest.mark.parametrize(
    "text",
    [
        "",
        "G:0,0,0",
        "G:0,0,0;;X:0.5,0,0",
        "G:0,0,0;G:0,0,0",
        "G:0,0,0|X:0.5,0,0",
        "G:0,0,0;X:0.5,0",
        "G:0,0,0;X:0.5,0,0;",
        ":0,0,0;X:0.5,0,0",
    ],
)
def test_manual_path_rejects_invalid_or_discontinuous_input(text):
    with pytest.raises(InputError):
        kpoints.parse_manual_path(text)


def test_read_manual_path_ignores_blank_and_comment_lines(tmp_path):
    path = _write(
        tmp_path,
        "path.txt",
        "# path\nG:0,0,0\n\nX:0.5,0,0\n",
    )

    assert kpoints.read_manual_path(path) == [
        ["G", 0.0, 0.0, 0.0],
        ["X", 0.5, 0.0, 0.0],
    ]


def test_read_manual_path_missing_file_is_io_error(tmp_path):
    with pytest.raises(FileIOError):
        kpoints.read_manual_path(tmp_path / "missing.txt")


def test_explicit_points_text_supports_comments_and_commas():
    points = kpoints.parse_explicit_points("# points\n0,0,0,0.25\n0.5 0 0 0.75 # second\n")

    assert points == [[0.0, 0.0, 0.0, 0.25], [0.5, 0.0, 0.0, 0.75]]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "0 0 0 1.0\n0 0 0 0.0\n",
        "0 0 0 0.4\n0.5 0 0 0.4\n",
        "0 0 0 0.5\n0.5 0 0\n",
        "0 0 nan 1.0\n",
    ],
)
def test_explicit_points_reject_invalid_weights_or_rows(text):
    with pytest.raises(InputError):
        kpoints.parse_explicit_points(text)


def test_read_explicit_points_file(tmp_path):
    path = _write(tmp_path, "points.txt", "0 0 0 0.5\n0.5 0 0 0.5\n")
    assert kpoints.read_explicit_points(path) == [
        [0.0, 0.0, 0.0, 0.5],
        [0.5, 0.0, 0.0, 0.5],
    ]


@pytest.mark.parametrize(
    "text",
    [
        "0,0,0;0,1,0",
        "0,0,0;0,1,0;0,0",
        "0,0,0;0,1,0;0,0,0",
        "0,0,0;0,1,0;nan,0,0",
    ],
)
def test_generators_reject_invalid_matrices(text):
    with pytest.raises(InputError):
        kpoints.parse_generators(text)


def test_build_fragment_rejects_wrong_mode_options():
    with pytest.raises(InputError):
        kpoints.build_fragment("gamma", grid=[2, 2, 2])
    with pytest.raises(InputError):
        kpoints.build_fragment("automatic", grid=[2, 2, 2], points=[[0, 0, 0, 1]])
    with pytest.raises(InputError):
        kpoints.build_fragment("spacing", spacing=0.2, path=[[0, 0, 0], [1, 0, 0]])
    with pytest.raises(InputError):
        kpoints.build_fragment("line", npoints=2)
    with pytest.raises(InputError):
        kpoints.build_fragment("line", npoints=0, path=[[0, 0, 0], [1, 0, 0]])


def test_build_fragment_rejects_bad_grid_spacing_and_shift():
    with pytest.raises(InputError):
        kpoints.build_fragment("automatic", grid=[2, 0, 2])
    with pytest.raises(InputError):
        kpoints.build_fragment("automatic", grid=[2, 2, 2], shift=[0, 2, 0])
    with pytest.raises(InputError):
        kpoints.build_fragment("spacing", spacing=0.0)
    with pytest.raises(InputError):
        kpoints.build_fragment("spacing", spacing=float("nan"))


def test_parse_generators_checks_non_singular_basis():
    with pytest.raises(InputError):
        kpoints.parse_generators("1,0,0;0,1,0;1,1,0")
