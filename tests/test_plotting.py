"""Plotting tests with matplotlib available."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from ares_tools.core.errors import EXIT_INPUT, FileIOError, InputError, UsageError
from ares_tools.plotting import bands as bands_plotting
from ares_tools.plotting import dos as dos_plotting
from ares_tools.plotting import epc as epc_plotting
from ares_tools.plotting import optics as optics_plotting
from ares_tools.plotting import pao as pao_plotting
from ares_tools.plotting import (
    plot_bands,
    plot_dos,
    plot_optics,
    plot_pao_eps,
    plot_pao_table,
    plot_phonon_spectrum,
)
from ares_tools.plotting._common import (
    HARTREE_TO_EV,
    apply_scientific_style,
    apply_y_scale,
    format_high_symmetry_label,
    import_pyplot,
    resolve_image_path,
    select_colormap,
)
from ares_tools.results.bands import read as read_bands
from ares_tools.results.dos import read_projected, read_total
from ares_tools.results.epc import read_phonon_spectrum
from ares_tools.results.optics import read as read_optics
from ares_tools.results.pao import read_pao_eps
from ares_tools.results.pao import read_table as read_pao_table

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
OPTICS_FIXTURE = Path(__file__).parent / "fixtures" / "optics" / "si2.optics.dat"
PAO_EPS_FIXTURE = Path(__file__).parent / "fixtures" / "pao" / "workflow.pao.eps.dat"
PAO_SIGMA_FIXTURE = Path(__file__).parent / "fixtures" / "pao" / "workflow.pao.sigma.dat"
BANDS_SI = FIXTURES / "bands_si_gamma" / "ares.bands.dat"
BANDS_O2 = FIXTURES / "bands_o2_spin" / "ares.bands.dat"
PHONON_SPECTRUM = FIXTURES.parent / "epc" / "phonon_spectrum.dat"
SCF_EIGEN = FIXTURES / "scf_si_gamma" / "ares.eigen.dat"
SI_DOS = FIXTURES / "pdos_si_gamma" / "ares.dos.dat"
SPIN_DOS = FIXTURES / "pdos_o2_spin" / "ares.dos.dat"
SI_PDOS = FIXTURES / "pdos_si_gamma" / "ares.pdos.dat"
SPIN_PDOS = FIXTURES / "pdos_o2_spin" / "ares.pdos.dat"


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def _capture_figure(monkeypatch, module):
    captured = {}

    def finalize_figure(pyplot, figure, **kwargs):
        captured["figure"] = figure
        captured["kwargs"] = kwargs
        pyplot.close(figure)
        return Path(kwargs["output"])

    monkeypatch.setattr(module, "finalize_figure", finalize_figure)
    return captured


def test_plot_bands_x_axis_uses_high_symmetry_nodes(tmp_path, monkeypatch):
    data = read_bands(BANDS_SI)
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(data, tmp_path / "bands.png")

    axis = captured["figure"].axes[0]
    max_coordinate = max(row.path_coordinate for row in data.rows)
    assert axis.get_xlim()[0] == pytest.approx(0.0)
    assert axis.get_xlim()[1] == pytest.approx(max_coordinate)
    assert [label.get_text() for label in axis.get_xticklabels()] == [r"$\Gamma$", "L"]
    assert axis.get_xlabel() == ""


def test_plot_bands_energy_is_shifted_by_fermi(tmp_path, monkeypatch):
    data = read_bands(BANDS_SI)
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(data, tmp_path / "bands.png")

    axis = captured["figure"].axes[0]
    fermi = data.fermi_energy_ha * HARTREE_TO_EV
    band_one = sorted(
        (row for row in data.rows if row.band_index == 1),
        key=lambda row: row.k_index,
    )
    expected = [row.eigenvalue_ev - fermi for row in band_one]
    assert axis.get_ylabel() == r"$E - E_{\mathrm{F}}$ (eV)"
    assert list(axis.lines[0].get_ydata()) == pytest.approx(expected)


def test_plot_eigen_energy_is_shifted_by_fermi(tmp_path, monkeypatch):
    data = read_bands(SCF_EIGEN)
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(data, tmp_path / "eigen.png")

    axis = captured["figure"].axes[0]
    fermi = data.fermi_energy_ev
    band_one = sorted(
        (row for row in data.rows if row.band_index == 1),
        key=lambda row: row.k_index,
    )
    expected = [row.eigenvalue_ev - fermi for row in band_one]
    assert axis.get_ylabel() == r"$E - E_{\mathrm{F}}$ (eV)"
    assert list(axis.lines[0].get_ydata()) == pytest.approx(expected)


def test_plot_bands_energy_window(tmp_path, monkeypatch):
    data = read_bands(BANDS_SI)
    before = data
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(
        data,
        tmp_path / "bands_window.png",
        energy_min=-5.0,
        energy_max=5.0,
    )

    axis = captured["figure"].axes[0]
    assert axis.get_ylim() == pytest.approx((-5.0, 5.0))
    assert data == before
    band_one = sorted(
        (row for row in data.rows if row.band_index == 1),
        key=lambda row: row.k_index,
    )
    assert len(axis.lines[0].get_ydata()) == len(band_one)


def test_plot_bands_energy_window_invalid(tmp_path):
    with pytest.raises(InputError):
        plot_bands(
            read_bands(BANDS_SI),
            tmp_path / "bands_window.png",
            energy_min=5.0,
            energy_max=-5.0,
        )


def test_plot_bands_energy_window_without_fermi_uses_absolute_energy(
    tmp_path,
    monkeypatch,
):
    data = replace(
        read_bands(BANDS_SI),
        fermi_energy_ha=None,
        fermi_up_ha=None,
        fermi_down_ha=None,
    )
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(
        data,
        tmp_path / "bands_window.png",
        energy_min=-5.0,
        energy_max=5.0,
    )

    axis = captured["figure"].axes[0]
    assert axis.get_ylabel() == "Energy (eV)"
    assert axis.get_ylim() == pytest.approx((-5.0, 5.0))


def test_plot_bands_schema_1(tmp_path):
    data = read_bands(BANDS_SI)
    before = read_bands(BANDS_SI)

    output = plot_bands(data, tmp_path / "bands.png")

    _assert_png(output)
    assert data == before


def test_plot_bands_spin_schema_2(tmp_path):
    output = plot_bands(read_bands(BANDS_O2), tmp_path / "bands_spin.png")
    _assert_png(output)


def test_plot_bands_uses_black_lines_and_inward_y_tick_marks(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(read_bands(BANDS_SI), tmp_path / "bands.png")

    axis = captured["figure"].axes[0]
    band_colors = {
        line.get_color() for line in axis.lines if line.get_linewidth() == pytest.approx(1.25)
    }
    assert band_colors == {"#1A1A1A"}
    assert captured["kwargs"]["y_tick_marks"] is True


def test_plot_bands_spin_channels_share_one_axis(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(read_bands(BANDS_O2), tmp_path / "bands_spin.png")

    figure = captured["figure"]
    assert len(figure.axes) == 1
    axis = figure.axes[0]
    band_colors = {
        line.get_color() for line in axis.lines if line.get_linewidth() == pytest.approx(1.25)
    }
    assert band_colors == {"#1A1A1A", "#C83E37"}
    labels = [text.get_text() for text in axis.get_legend().texts]
    assert labels == ["Spin up", "Spin down"]


def test_plot_bands_spin_uses_scalar_fermi_shift(tmp_path, monkeypatch):
    data = read_bands(BANDS_O2)
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(data, tmp_path / "bands_spin.png")

    assert data.fermi_energy_ha is None
    scalar_fermi = (data.fermi_up_ha + data.fermi_down_ha) / 2
    axis = captured["figure"].axes[0]
    for spin, color in ((1, "#1A1A1A"), (2, "#C83E37")):
        band_one = sorted(
            (row for row in data.rows if row.spin == spin and row.band_index == 1),
            key=lambda row: row.k_index,
        )
        expected = [row.eigenvalue_ev - scalar_fermi * HARTREE_TO_EV for row in band_one]
        line = next(
            line
            for line in axis.lines
            if line.get_linewidth() == pytest.approx(1.25) and line.get_color() == color
        )
        assert list(line.get_ydata()) == pytest.approx(expected)


def test_plot_bands_spin_prefers_scalar_fermi(tmp_path, monkeypatch):
    data = replace(read_bands(BANDS_O2), fermi_energy_ha=-0.1)
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(data, tmp_path / "bands_spin.png")

    axis = captured["figure"].axes[0]
    for spin, color in ((1, "#1A1A1A"), (2, "#C83E37")):
        band_one = sorted(
            (row for row in data.rows if row.spin == spin and row.band_index == 1),
            key=lambda row: row.k_index,
        )
        expected = [row.eigenvalue_ev - data.fermi_energy_ha * HARTREE_TO_EV for row in band_one]
        line = next(
            line
            for line in axis.lines
            if line.get_linewidth() == pytest.approx(1.25) and line.get_color() == color
        )
        assert list(line.get_ydata()) == pytest.approx(expected)


def test_plot_bands_uses_fermi_override(tmp_path, monkeypatch):
    data = read_bands(BANDS_O2)
    captured = _capture_figure(monkeypatch, bands_plotting)

    plot_bands(data, tmp_path / "bands_spin.png", fermi_energy_ha=-0.1)

    axis = captured["figure"].axes[0]
    for spin, color in ((1, "#1A1A1A"), (2, "#C83E37")):
        band_one = sorted(
            (row for row in data.rows if row.spin == spin and row.band_index == 1),
            key=lambda row: row.k_index,
        )
        expected = [row.eigenvalue_ev - (-0.1 * HARTREE_TO_EV) for row in band_one]
        line = next(
            line
            for line in axis.lines
            if line.get_linewidth() == pytest.approx(1.25) and line.get_color() == color
        )
        assert list(line.get_ydata()) == pytest.approx(expected)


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


def test_plot_phonon_spectrum_uses_one_color_and_inward_y_tick_marks(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, epc_plotting)

    plot_phonon_spectrum(read_phonon_spectrum(PHONON_SPECTRUM), tmp_path / "phonon.png")

    axis = captured["figure"].axes[0]
    band_colors = {
        line.get_color() for line in axis.lines if line.get_linewidth() == pytest.approx(1.25)
    }
    assert band_colors == {"#1A1A1A"}
    assert captured["kwargs"]["y_tick_marks"] is True


def test_plot_dos_scalar(tmp_path):
    output = plot_dos(read_total(SI_DOS), tmp_path / "dos.png")
    _assert_png(output)


def test_plot_dos_scalar_axis_starts_at_zero(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, dos_plotting)

    plot_dos(read_total(SI_DOS), tmp_path / "dos.png")

    axis = captured["figure"].axes[0]
    assert axis.get_ylim()[0] == pytest.approx(0.0)
    fermi_lines = [line for line in axis.lines if line.get_linestyle() == "--"]
    assert fermi_lines
    for line in fermi_lines:
        xdata = line.get_xdata()
        assert xdata[0] == pytest.approx(xdata[1])


def test_plot_dos_spin(tmp_path):
    output = plot_dos(read_total(SPIN_DOS), tmp_path / "dos_spin.png")
    _assert_png(output)


def test_plot_dos_spin_is_mirrored(tmp_path, monkeypatch):
    data = read_total(SPIN_DOS)
    captured = _capture_figure(monkeypatch, dos_plotting)

    plot_dos(data, tmp_path / "dos_spin.png")

    figure = captured["figure"]
    assert len(figure.axes) == 1
    axis = figure.axes[0]
    lower, upper = axis.get_ylim()
    assert lower < 0 < upper
    assert lower == pytest.approx(-upper)
    labels = [text.get_text() for text in axis.get_legend().texts]
    assert labels == ["Spin up", "Spin down"]
    assert any(min(line.get_ydata()) < 0 for line in axis.lines if line.get_linestyle() == "-")
    fermi_lines = [line for line in axis.lines if line.get_linestyle() == "--"]
    assert len(fermi_lines) == 1
    assert fermi_lines[0].get_xdata()[0] == pytest.approx(0.0)
    assert axis.get_xlabel() == r"$E - E_{\mathrm{F}}$ (eV)"
    assert axis.lines[0].get_xdata()[0] == pytest.approx(
        data.rows[0].energy_ev - data.target_fermi_energy_ev
    )


def test_plot_pdos_scalar(tmp_path):
    output = plot_dos(read_projected(SI_PDOS), tmp_path / "pdos.png")
    _assert_png(output)


def test_plot_pdos_spin(tmp_path):
    output = plot_dos(read_projected(SPIN_PDOS), tmp_path / "pdos_spin.png")
    _assert_png(output)


def test_plot_pdos_scalar_axis_starts_at_zero(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, dos_plotting)

    plot_dos(read_projected(SI_PDOS), tmp_path / "pdos.png")

    axis = captured["figure"].axes[0]
    assert axis.get_ylim()[0] == pytest.approx(0.0)


def test_plot_pdos_spin_is_mirrored(tmp_path, monkeypatch):
    data = read_projected(SPIN_PDOS)
    captured = _capture_figure(monkeypatch, dos_plotting)

    plot_dos(data, tmp_path / "pdos_spin.png")

    figure = captured["figure"]
    assert len(figure.axes) == 1
    axis = figure.axes[0]
    lower, upper = axis.get_ylim()
    assert lower < 0 < upper
    assert lower == pytest.approx(-upper)
    legend = axis.get_legend()
    assert legend is not None
    assert legend.get_title().get_text() == "Spin up (+) / Spin down (-)"
    assert any(min(line.get_ydata()) < 0 for line in axis.lines if line.get_linestyle() == "-")
    fermi_lines = [line for line in axis.lines if line.get_linestyle() == "--"]
    assert len(fermi_lines) == 1
    assert fermi_lines[0].get_xdata()[0] == pytest.approx(0.0)
    assert axis.get_xlabel() == r"$E - E_{\mathrm{F}}$ (eV)"
    assert axis.lines[0].get_xdata()[0] == pytest.approx(
        data.rows[0].energy_ev - data.target_fermi_energy_ev
    )


def test_plot_dos_energy_window(tmp_path):
    output = plot_dos(
        read_total(SPIN_DOS),
        tmp_path / "window.png",
        energy_min=-2.0,
        energy_max=5.0,
        energy_unit="ev",
    )
    _assert_png(output)


def test_plot_dos_energy_window_in_ha(tmp_path):
    output = plot_dos(
        read_total(SPIN_DOS),
        tmp_path / "window_ha.png",
        energy_min=-0.05,
        energy_max=0.2,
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


def test_plot_dos_energy_window_uses_xlim_without_dropping_rows(tmp_path, monkeypatch):
    data = read_total(SPIN_DOS)
    captured = _capture_figure(monkeypatch, dos_plotting)

    plot_dos(
        data,
        tmp_path / "window.png",
        energy_min=-2.0,
        energy_max=5.0,
    )

    axis = captured["figure"].axes[0]
    assert len(axis.lines[0].get_xdata()) == len(data.rows)
    assert axis.get_xlim() == pytest.approx((-2.0, 5.0))


def test_plot_dos_without_fermi_uses_absolute_axis(tmp_path, monkeypatch):
    data = replace(
        read_total(SI_DOS),
        target_fermi_energy_ev=None,
        source_fermi_energy_ev=None,
        target_fermi_energy_ha=None,
        source_fermi_energy_ha=None,
    )
    captured = _capture_figure(monkeypatch, dos_plotting)

    plot_dos(data, tmp_path / "dos_abs.png")

    axis = captured["figure"].axes[0]
    assert axis.get_xlabel() == "Energy (eV)"
    assert [line for line in axis.lines if line.get_linestyle() == "--"] == []
    assert axis.lines[0].get_xdata()[0] == pytest.approx(data.rows[0].energy_ev)


@pytest.mark.parametrize(
    "kwargs",
    [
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


def test_scientific_style_applies_publication_defaults():
    from matplotlib.ticker import AutoMinorLocator

    pyplot = import_pyplot(show=False)
    figure, axis = pyplot.subplots()
    axis.plot([0.0, 1.0], [0.0, 1.0], label="x")
    axis.legend()
    axis.set_xlabel("Energy (eV)")
    axis.set_ylabel("DOS")
    axis.set_title("Test")

    apply_scientific_style(figure)

    assert figure.get_facecolor()[:3] == (1.0, 1.0, 1.0)
    assert all(spine.get_linewidth() == 1.0 for spine in axis.spines.values())
    assert axis.xaxis.get_tick_params()["direction"] == "in"
    assert axis.xaxis.get_tick_params()["top"] is True
    assert axis.yaxis.get_tick_params()["direction"] == "in"
    assert axis.yaxis.get_tick_params()["right"] is True
    assert "DejaVu Serif" in axis.xaxis.label.get_fontfamily()
    assert axis.xaxis.label.get_fontsize() == 11
    assert "DejaVu Serif" in axis.get_xticklabels()[0].get_fontfamily()
    assert axis.get_xticklabels()[0].get_fontsize() == 9.5
    assert isinstance(axis.yaxis.get_minor_locator(), AutoMinorLocator)
    assert isinstance(axis.xaxis.get_minor_locator(), AutoMinorLocator)
    assert axis.get_legend().get_frame_on() is False
    pyplot.close(figure)


def test_scientific_style_can_hide_y_tick_marks():
    pyplot = import_pyplot(show=False)
    figure, axis = pyplot.subplots()
    axis.set_ylabel("Energy (eV)")

    apply_scientific_style(figure, y_tick_marks=False)

    params = axis.yaxis.get_tick_params(which="major")
    minor_params = axis.yaxis.get_tick_params(which="minor")
    assert params["left"] is False
    assert params["right"] is False
    assert params["length"] == 0
    assert params["labelleft"] is True
    assert minor_params["left"] is False
    assert minor_params["length"] == 0
    pyplot.close(figure)


def test_plot_optics_uses_independent_component_panels(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, optics_plotting)

    plot_optics(read_optics(OPTICS_FIXTURE), tmp_path / "optics.png")

    axes = captured["figure"].axes
    assert [axis.get_title() for axis in axes] == [
        "xx (Re)",
        "xx (Im)",
        "yy (Re)",
        "yy (Im)",
        "zz (Re)",
        "zz (Im)",
        "xy (Re)",
        "xy (Im)",
        "xz (Re)",
        "xz (Im)",
        "yz (Re)",
        "yz (Im)",
    ]
    assert all(
        len([line for line in axis.lines if line.get_linewidth() == pytest.approx(1.35)]) == 1
        for axis in axes
    )
    assert all(axis.get_shared_y_axes().get_siblings(axis) == [axis] for axis in axes)
    assert axes[0].get_ylim() != axes[1].get_ylim()
    assert axes[0].get_ylim() != axes[6].get_ylim()
    assert [line.get_label() for line in axes[0].lines if not line.get_label().startswith("_")] == [
        r"$\mathrm{Re}\,\varepsilon$"
    ]
    assert [line.get_label() for line in axes[1].lines if not line.get_label().startswith("_")] == [
        r"$\mathrm{Im}\,\varepsilon$"
    ]
    assert [axis.get_ylabel() for axis in axes[:2]] == [
        r"$\mathrm{Re}\,\varepsilon$",
        r"$\mathrm{Im}\,\varepsilon$",
    ]


def test_plot_optics_single_component_real_part(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, optics_plotting)

    plot_optics(
        read_optics(OPTICS_FIXTURE),
        tmp_path / "optics.png",
        component="xx",
        part="real",
    )

    axes = captured["figure"].axes
    assert len(axes) == 1
    assert axes[0].get_title() == "xx"
    assert len([line for line in axes[0].lines if line.get_linewidth() == pytest.approx(1.35)]) == 1
    assert axes[0].lines[0].get_label() == r"$\mathrm{Re}\,\varepsilon$"
    assert axes[0].get_ylabel() == r"$\mathrm{Re}\,\varepsilon$"


def test_plot_optics_single_component_separates_real_and_imag(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, optics_plotting)

    plot_optics(read_optics(OPTICS_FIXTURE), tmp_path / "optics.png", component="xx")

    axes = captured["figure"].axes
    assert [axis.get_title() for axis in axes] == ["xx (Re)", "xx (Im)"]
    assert all(
        len([line for line in axis.lines if line.get_linewidth() == pytest.approx(1.35)]) == 1
        for axis in axes
    )
    assert all(axis.get_shared_y_axes().get_siblings(axis) == [axis] for axis in axes)
    assert axes[0].get_ylim() != axes[1].get_ylim()
    assert [axis.get_ylabel() for axis in axes] == [
        r"$\mathrm{Re}\,\varepsilon$",
        r"$\mathrm{Im}\,\varepsilon$",
    ]


def test_plot_pao_eps_uses_independent_component_panels(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, pao_plotting)

    plot_pao_eps(read_pao_eps(PAO_EPS_FIXTURE), tmp_path / "pao_eps.png")

    axes = captured["figure"].axes
    assert [axis.get_title() for axis in axes] == [
        "xx (Re)",
        "xx (Im)",
        "yy (Re)",
        "yy (Im)",
        "zz (Re)",
        "zz (Im)",
        "xy (Re)",
        "xy (Im)",
        "xz (Re)",
        "xz (Im)",
        "yz (Re)",
        "yz (Im)",
    ]
    assert all(
        len([line for line in axis.lines if line.get_linewidth() == pytest.approx(1.35)]) == 1
        for axis in axes
    )
    assert all(axis.get_shared_y_axes().get_siblings(axis) == [axis] for axis in axes)
    assert axes[0].get_ylim() != axes[1].get_ylim()
    assert [axis.get_ylabel() for axis in axes[:2]] == [
        r"$\mathrm{Re}\,\varepsilon$",
        r"$\mathrm{Im}\,\varepsilon$",
    ]


def test_plot_pao_sigma_uses_independent_component_panels(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, pao_plotting)

    plot_pao_table(
        "sigma",
        read_pao_table(PAO_SIGMA_FIXTURE).to_dataset(),
        tmp_path / "pao_sigma.png",
    )

    axes = captured["figure"].axes
    assert [axis.get_title() for axis in axes] == [
        "xx (Re)",
        "xx (Im)",
        "yy (Re)",
        "yy (Im)",
        "zz (Re)",
        "zz (Im)",
        "xy (Re)",
        "xy (Im)",
        "xz (Re)",
        "xz (Im)",
        "yz (Re)",
        "yz (Im)",
    ]
    assert all(
        len([line for line in axis.lines if line.get_linewidth() == pytest.approx(1.35)]) == 1
        for axis in axes
    )
    assert all(axis.get_shared_y_axes().get_siblings(axis) == [axis] for axis in axes)
    assert axes[0].get_ylim() != axes[1].get_ylim()
    assert [axis.get_ylabel() for axis in axes[:2]] == [
        r"$\mathrm{Re}\,\sigma$",
        r"$\mathrm{Im}\,\sigma$",
    ]


def test_plot_pao_eps_uses_requested_y_scale(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, pao_plotting)

    plot_pao_eps(
        read_pao_eps(PAO_EPS_FIXTURE),
        tmp_path / "pao_eps.png",
        component="xx",
        yscale="symlog",
        linthresh=0.05,
    )

    axes = captured["figure"].axes
    assert [axis.get_yscale() for axis in axes] == ["symlog", "symlog"]
    assert [axis.get_ylabel() for axis in axes] == [
        r"$\mathrm{Re}\,\varepsilon$",
        r"$\mathrm{Im}\,\varepsilon$",
    ]


def test_plot_pao_sigma_uses_requested_log_scale(tmp_path, monkeypatch):
    captured = _capture_figure(monkeypatch, pao_plotting)

    plot_pao_table(
        "sigma",
        read_pao_table(PAO_SIGMA_FIXTURE).to_dataset(),
        tmp_path / "pao_sigma.png",
        component="xx",
        yscale="log",
    )

    axes = captured["figure"].axes
    assert [axis.get_yscale() for axis in axes] == ["log", "log"]
    assert [axis.get_ylabel() for axis in axes] == [
        r"$\mathrm{Re}\,\sigma$",
        r"$\mathrm{Im}\,\sigma$",
    ]


def test_apply_y_scale_validates_options_and_data():
    pyplot = import_pyplot(show=False)
    figure, axis = pyplot.subplots()
    axis.plot([0.0, 1.0], [1.0, 2.0])

    with pytest.raises(InputError, match="unsupported y-axis scale"):
        apply_y_scale(axis, "cube")
    with pytest.raises(InputError, match="linthresh is only valid"):
        apply_y_scale(axis, "linear", 0.1)
    with pytest.raises(InputError, match="positive finite"):
        apply_y_scale(axis, "symlog", 0.0)

    axis.plot([0.0, 1.0], [-1.0, 0.0])
    with pytest.raises(InputError, match="positive data"):
        apply_y_scale(axis, "log")
    pyplot.close(figure)


def test_scientific_style_keeps_nonlinear_minor_locators():
    from matplotlib.ticker import AutoMinorLocator

    pyplot = import_pyplot(show=False)
    figure, axes = pyplot.subplots(2)
    axes[0].plot([0.0, 1.0], [1.0, 10.0])
    axes[0].set_yscale("log")
    axes[1].plot([0.0, 1.0], [-1.0, 1.0])
    axes[1].set_yscale("symlog", linthresh=0.1)

    apply_scientific_style(figure)

    assert axes[0].get_yscale() == "log"
    assert axes[1].get_yscale() == "symlog"
    assert not isinstance(axes[0].yaxis.get_minor_locator(), AutoMinorLocator)
    assert not isinstance(axes[1].yaxis.get_minor_locator(), AutoMinorLocator)
    pyplot.close(figure)


def test_apply_y_scale_keeps_visible_ticks_on_narrow_ranges():
    from matplotlib.ticker import MaxNLocator

    pyplot = import_pyplot(show=False)
    figure, axis = pyplot.subplots()
    axis.plot([0.0, 1.0], [1.83, 1.91])
    apply_y_scale(axis, "symlog", 0.1)

    assert isinstance(axis.yaxis.get_major_locator(), MaxNLocator)
    figure.canvas.draw()
    labels = [label.get_text() for label in axis.get_yticklabels() if label.get_text()]
    assert len(labels) >= 3
    assert all("10^{" in label for label in labels)
    assert len(axis.get_yticks(minor=True)) > 0
    pyplot.close(figure)


def test_apply_y_scale_keeps_symlog_ticks_on_wide_ranges():
    pyplot = import_pyplot(show=False)
    figure, axis = pyplot.subplots()
    axis.plot([0.0, 1.0], [-100.0, 10.0])
    apply_y_scale(axis, "symlog", 0.1)

    assert axis.yaxis.get_major_locator().__class__.__name__ == "SymmetricalLogLocator"
    figure.canvas.draw()
    labels = [label.get_text() for label in axis.get_yticklabels() if label.get_text()]
    assert any("10" in label for label in labels)
    assert any("-" in label or "\u2212" in label for label in labels)
    assert len(axis.get_yticks(minor=True)) > 0
    pyplot.close(figure)


def test_apply_y_scale_log_adds_minor_ticks_and_power_labels():
    pyplot = import_pyplot(show=False)
    figure, axis = pyplot.subplots()
    axis.plot([0.0, 1.0], [1.0, 1000.0])
    apply_y_scale(axis, "log")

    figure.canvas.draw()
    labels = [label.get_text() for label in axis.get_yticklabels() if label.get_text()]
    assert labels
    assert all("10^{" in label for label in labels)
    assert len(axis.get_yticks(minor=True)) > 0
    pyplot.close(figure)


def test_format_high_symmetry_label():
    assert format_high_symmetry_label("G") == r"$\Gamma$"
    assert format_high_symmetry_label("Gamma|L") == r"$\Gamma$|L"
    assert format_high_symmetry_label("X|M") == "X|M"


def test_select_colormap():
    assert select_colormap([1.0, 2.0, 3.0]) == ("viridis", None, None)
    assert select_colormap([-2.0, 1.5]) == ("RdBu_r", -2.0, 2.0)
    assert select_colormap([0.0, 1.0]) == ("viridis", None, None)


def test_scientific_style_handles_3d_axes():
    pyplot = import_pyplot(show=False)
    figure = pyplot.figure()
    axis = figure.add_subplot(111, projection="3d")
    axis.scatter([0.0], [0.0], [0.0], c=[1.0])
    axis.set_xlabel("x")
    axis.set_ylabel("y")
    axis.set_zlabel("z")

    apply_scientific_style(figure)

    assert "DejaVu Serif" in axis.xaxis.label.get_fontfamily()
    assert axis.xaxis.label.get_fontsize() == 11
    pyplot.close(figure)


def test_plot_pao_derived_uses_grid_layout(tmp_path, monkeypatch):
    derived_fixture = Path(__file__).parent / "fixtures" / "pao" / "workflow.pao.derived.dat"
    captured = _capture_figure(monkeypatch, pao_plotting)

    plot_pao_table(
        "derived",
        read_pao_table(derived_fixture).to_dataset(),
        tmp_path / "derived.png",
    )

    figure = captured["figure"]
    assert len(figure.axes) == 6
    assert len([axis for axis in figure.axes if axis.get_visible()]) == 5
