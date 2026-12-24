"""Plotting tests with matplotlib available."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

from ares_tools.core.errors import EXIT_INPUT, FileIOError, InputError, UsageError
from ares_tools.plotting import plot_bands, plot_dos
from ares_tools.plotting._common import resolve_image_path
from ares_tools.results.bands import read as read_bands
from ares_tools.results.dos import read_projected, read_total

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
BANDS_SI = FIXTURES / "bands_si_gamma" / "ares.bands.dat"
BANDS_O2 = FIXTURES / "bands_o2_spin" / "ares.bands.dat"
SCF_EIGEN = FIXTURES / "scf_si_gamma" / "ares.eigen.dat"
SI_DOS = FIXTURES / "pdos_si_gamma" / "ares.dos.dat"
SPIN_DOS = FIXTURES / "pdos_o2_spin" / "ares.dos.dat"
SI_PDOS = FIXTURES / "pdos_si_gamma" / "ares.pdos.dat"
SPIN_PDOS = FIXTURES / "pdos_o2_spin" / "ares.pdos.dat"


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_plot_bands_schema_1(tmp_path):
    data = read_bands(BANDS_SI)
    before = read_bands(BANDS_SI)

    output = plot_bands(data, tmp_path / "bands.png")

    _assert_png(output)
    assert data == before


def test_plot_bands_spin_schema_2(tmp_path):
    output = plot_bands(read_bands(BANDS_O2), tmp_path / "bands_spin.png")
    _assert_png(output)


def test_plot_eigen_uses_index_axis(tmp_path):
    output = plot_bands(read_bands(SCF_EIGEN), tmp_path / "eigen.png")
    _assert_png(output)


@pytest.mark.parametrize(
    ("suffix", "magic"),
    [
        (".png", b"\x89PNG\r\n\x1a\n"),
        (".pdf", b"%PDF-"),
        (".svg", b"<svg"),
    ],
)
def test_plot_bands_formats(tmp_path, suffix, magic):
    output = plot_bands(read_bands(BANDS_SI), tmp_path / f"bands{suffix}")

    assert output.suffix == suffix
    assert magic in output.read_bytes()[:2048]


def test_plot_dos_scalar(tmp_path):
    output = plot_dos(read_total(SI_DOS), tmp_path / "dos.png")
    _assert_png(output)


def test_plot_dos_spin(tmp_path):
    output = plot_dos(read_total(SPIN_DOS), tmp_path / "dos_spin.png")
    _assert_png(output)


def test_plot_pdos_scalar(tmp_path):
    output = plot_dos(read_projected(SI_PDOS), tmp_path / "pdos.png")
    _assert_png(output)


def test_plot_pdos_spin(tmp_path):
    output = plot_dos(read_projected(SPIN_PDOS), tmp_path / "pdos_spin.png")
    _assert_png(output)


def test_plot_dos_energy_window(tmp_path):
    output = plot_dos(
        read_total(SPIN_DOS),
        tmp_path / "window.png",
        energy_min=-10.0,
        energy_max=-5.0,
        energy_unit="ev",
    )
    _assert_png(output)


def test_plot_dos_energy_window_in_ha(tmp_path):
    output = plot_dos(
        read_total(SPIN_DOS),
        tmp_path / "window_ha.png",
        energy_min=-0.4,
        energy_max=-0.2,
        energy_unit="ha",
    )
    _assert_png(output)


def test_plot_dos_empty_energy_window(tmp_path):
    with pytest.raises(InputError, match="no DOS rows") as error:
        plot_dos(
            read_total(SI_DOS),
            tmp_path / "empty.png",
            energy_min=100.0,
            energy_max=200.0,
            energy_unit="ev",
        )

    assert error.value.exit_code == EXIT_INPUT


@pytest.mark.parametrize(
    "kwargs",
    [
        {"energy_min": -1.0, "energy_max": 1.0},
        {"energy_unit": "ev"},
        {"energy_min": -1.0, "energy_max": 1.0, "energy_unit": "ry"},
        {"energy_min": 1.0, "energy_max": -1.0, "energy_unit": "ev"},
        {"energy_min": float("inf"), "energy_max": 1.0, "energy_unit": "ev"},
    ],
)
def test_plot_dos_invalid_energy_window(tmp_path, kwargs):
    with pytest.raises(InputError):
        plot_dos(read_total(SI_DOS), tmp_path / "bad.png", **kwargs)


def test_plot_rejects_unsupported_format(tmp_path):
    with pytest.raises(InputError, match="unsupported image format"):
        plot_bands(read_bands(BANDS_SI), tmp_path / "bands.txt")


def test_resolve_image_path_defaults_and_dash(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path, image_format = resolve_image_path(None, "bands.png")
    assert path == tmp_path / "bands.png"
    assert image_format == "png"

    path, image_format = resolve_image_path(tmp_path / "bands", "ignored.png")
    assert path == tmp_path / "bands.png"
    assert image_format == "png"

    with pytest.raises(UsageError):
        resolve_image_path("-", "bands.png")


def test_plot_refuses_existing_without_force(tmp_path):
    target = tmp_path / "bands.png"
    target.write_bytes(b"old")

    with pytest.raises(FileIOError):
        plot_bands(read_bands(BANDS_SI), target)

    assert target.read_bytes() == b"old"


def test_plot_force_replaces_existing(tmp_path):
    target = tmp_path / "bands.png"
    target.write_bytes(b"old")

    output = plot_bands(read_bands(BANDS_SI), target, force=True)

    _assert_png(output)


def test_plot_headless_show_does_not_raise(tmp_path, monkeypatch):
    monkeypatch.setattr("ares_tools.plotting._common.display_available", lambda: False)

    output = plot_bands(read_bands(BANDS_SI), tmp_path / "show.png", show=True)

    _assert_png(output)
