"""ARES-EPC 文本/YAML 结果图。"""

from __future__ import annotations

from pathlib import Path

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    finalize_figure,
    import_pyplot,
    resolve_image_path,
)
from ares_tools.results.epc import (
    Alpha2fData,
    EpcTable,
    PhononDosData,
    PhononSpectrumData,
    PhononThermalData,
)

__all__ = [
    "plot_alpha2f",
    "plot_epc_table",
    "plot_phonon_dos",
    "plot_phonon_spectrum",
    "plot_phonon_thermal",
]


def plot_phonon_spectrum(
    data: PhononSpectrumData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot a phonon dispersion along the declared path."""

    if not data.distance:
        raise InputError("cannot plot empty phonon spectrum data")
    output_path, image_format = resolve_image_path(output, "epc_phonon_spectrum.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(8.0, 5.7))
    for mode in range(len(data.frequencies[0])):
        axis.plot(
            data.distance,
            [frequencies[mode] for frequencies in data.frequencies],
            color="black",
            linewidth=0.9,
        )
    positions, names = _mode_ticks(data.distance, data.labels, data.counts)
    if positions and positions[-1] > positions[0]:
        axis.set_xlim(positions[0], positions[-1])
    for position in positions[1:-1]:
        axis.axvline(position, color="0.75", linewidth=0.6, zorder=0)
    if positions:
        axis.set_xticks(positions)
        axis.set_xticklabels(names, fontsize=8)
    axis.axhline(0.0, color="0.35", linestyle="--", linewidth=0.8)
    axis.set_ylabel("Frequency (THz)")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
        y_tick_marks=False,
    )


def plot_phonon_dos(
    data: PhononDosData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot total phonon DOS, with Cartesian projections when present."""

    if not data.frequency_thz:
        raise InputError("cannot plot empty phonon DOS data")
    output_path, image_format = resolve_image_path(output, "epc_phonon_dos.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(8.0, 5.4))
    axis.plot(data.frequency_thz, data.total, linewidth=1.2, label="total")
    for name, values in data.cartesian:
        axis.plot(data.frequency_thz, values, linewidth=0.9, label=name)
    for name, values in data.projected:
        axis.plot(data.frequency_thz, values, linewidth=0.7, alpha=0.8, label=name)
    axis.set_xlabel("Frequency (THz)")
    axis.set_ylabel("DOS (states/THz)")
    axis.legend(fontsize=8)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def plot_epc_table(
    kind: str,
    data: EpcTable,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot the remaining EPC result families from their parsed table."""

    if not data.rows:
        raise InputError("cannot plot empty EPC result data")
    output_path, image_format = resolve_image_path(output, f"epc_{kind.replace('-', '_')}.png")
    pyplot = import_pyplot(show=show)
    if kind == "total-lambda":
        figure, axis = pyplot.subplots(figsize=(7.0, 4.8))
        _line(axis, data, _x_name(data, ("broadening_ev", "temperature_k")), "lambda")
        axis.set_ylabel("lambda")
    elif kind == "mode-coupling":
        figure, axis = pyplot.subplots(figsize=(7.5, 5.0))
        x = _values(data, "freq_thz")
        y = _values(data, "lambda_qnu")
        color = _values(data, "im_pi_mev")
        scatter = axis.scatter(x, y, c=color, s=8, cmap="viridis")
        figure.colorbar(scatter, ax=axis, label="Im Pi (meV)")
        axis.set_xlabel("Frequency (THz)")
        axis.set_ylabel("lambda_qnu")
    elif kind == "electron-self-energy":
        figure, axes = pyplot.subplots(2, 1, sharex=True, figsize=(7.5, 7.0))
        x = _values(data, "band")
        axes[0].scatter(x, _values(data, "re_sigma_ev"), s=8)
        axes[1].scatter(x, _values(data, "im_sigma_ev"), s=8)
        axes[0].set_ylabel("Re Sigma (eV)")
        axes[1].set_ylabel("Im Sigma (eV)")
        axes[1].set_xlabel("Band")
    elif kind in {"sc-mad", "sc-mcmillan"}:
        figure, axis = pyplot.subplots(figsize=(7.0, 4.8))
        _line(axis, data, _x_name(data, ("broadening_ev", "temperature_k")), "tc_k")
        axis.set_ylabel("Tc (K)")
    elif kind == "sc-eliashberg":
        figure, axis = pyplot.subplots(figsize=(6.0, 4.5))
        values = _values(data, "tc_k")
        labels = (
            ["Tc"] if len(values) == 1 else [f"row {index + 1}" for index in range(len(values))]
        )
        axis.bar(labels, values)
        axis.set_ylabel("Tc (K)")
    elif kind == "sc-eliashberg-search":
        figure, axis = pyplot.subplots(figsize=(7.0, 4.8))
        x = _values(data, "temperature_k")
        y = _values(data, "eta")
        axis.plot(x, y, marker="o")
        axis.axhline(1.0, color="0.4", linestyle="--", linewidth=0.8)
        axis.set_xlabel("Temperature (K)")
        axis.set_ylabel("eta")
    elif kind == "sc-eliashberg-gap":
        figure, axis = pyplot.subplots(figsize=(7.0, 4.8))
        axis.plot(_values(data, "temperature_k"), _values(data, "delta0_ev"), marker="o")
        axis.set_xlabel("Temperature (K)")
        axis.set_ylabel("Delta0 (eV)")
    else:
        raise InputError(
            f"unsupported EPC table plot kind: {kind!r}",
            hint="expected a registered EPC result kind",
        )
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _x_name(data: EpcTable, candidates: tuple[str, ...]) -> str:
    names = {column.name for column in data.columns}
    for name in candidates:
        if name in names:
            return name
    raise InputError(
        "EPC table has no supported independent-variable column",
        hint="expected one of: " + ", ".join(candidates),
    )


def _values(data: EpcTable, name: str) -> list[float]:
    for index, column in enumerate(data.columns):
        if column.name == name:
            values: list[float] = []
            for row in data.rows:
                value = row[index]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise InputError(f"EPC column {name!r} is not numeric")
                values.append(float(value))
            return values
    raise InputError(
        f"EPC table has no column {name!r}",
        hint="available columns: " + ", ".join(column.name for column in data.columns),
    )


def _line(axis: object, data: EpcTable, x_name: str, y_name: str) -> None:
    x = _values(data, x_name)
    y = _values(data, y_name)
    order = sorted(range(len(x)), key=x.__getitem__)
    axis.plot([x[index] for index in order], [y[index] for index in order], marker="o")
    axis.set_xlabel(_axis_label(x_name))


def _axis_label(name: str) -> str:
    if name == "broadening_ev":
        return "Broadening (eV)"
    if name == "temperature_k":
        return "Temperature (K)"
    return name


def plot_phonon_thermal(
    data: PhononThermalData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot free energy, entropy, and heat capacity in three panels."""

    if not data.temperatures:
        raise InputError("cannot plot empty phonon thermal data")
    output_path, image_format = resolve_image_path(output, "epc_phonon_thermal.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(3, 1, sharex=True, figsize=(7.5, 7.0))
    axes[0].plot(data.temperatures, data.free_energy, linewidth=1.1)
    axes[0].set_ylabel("F (eV)")
    axes[1].plot(data.temperatures, data.entropy, linewidth=1.1)
    axes[1].set_ylabel("S (eV/K)")
    axes[2].plot(data.temperatures, data.heat_capacity, linewidth=1.1)
    axes[2].set_ylabel("Cv (eV/K)")
    axes[2].set_xlabel("Temperature (K)")
    if data.zero_point_energy_ev is not None:
        axes[0].set_title(f"ZPE = {data.zero_point_energy_ev:.6g} eV")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def plot_alpha2f(
    data: Alpha2fData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot alpha2F and cumulative lambda for every broadening/temperature block."""

    if not data.blocks:
        raise InputError("cannot plot empty alpha2F data")
    output_path, image_format = resolve_image_path(output, "epc_alpha2f.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, sharex=True, figsize=(8.0, 7.0))
    for block in data.blocks:
        label = _block_label(data.method, block.temperature_k, block.broadening_ev)
        axes[0].plot(block.omega_thz, block.alpha2f, linewidth=1.0, label=label)
        axes[1].plot(block.omega_thz, block.lambda_cum, linewidth=1.0)
    axes[0].set_ylabel("alpha2F")
    axes[1].set_ylabel("lambda_cum")
    axes[1].set_xlabel("Frequency (THz)")
    axes[0].legend(fontsize=7, ncol=2)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _mode_ticks(
    distance: tuple[float, ...],
    labels: tuple[str, ...],
    counts: tuple[int, ...],
) -> tuple[list[float], list[str]]:
    if not labels or not counts or not distance:
        return [], []
    positions, names = [distance[0]], [labels[0]]
    index = 0
    used = 1
    for count in counts:
        index += count
        if index < len(distance) and used < len(labels):
            if abs(distance[index] - positions[-1]) < 1e-6:
                if names[-1].split("|")[-1] != labels[used]:
                    names[-1] += "|" + labels[used]
            else:
                positions.append(distance[index])
                names.append(labels[used])
            used += 1
    return positions, names


def _block_label(method: str, temperature_k: float, broadening_ev: float) -> str:
    if method == "finite-frequency":
        return f"T={temperature_k:g} K, sigma={broadening_ev:g} eV"
    return f"sigma={broadening_ev:g} eV"
