"""根据 ARES 报告和输入配置发现产物。

其他模块不各自猜文件名。
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from ares_tools.ares import vocabulary
from ares_tools.ares.config import load as load_config
from ares_tools.core.errors import AresToolsError, ArtifactError, FileIOError, InputError
from ares_tools.core.schemas import ARES_REPORT_SCHEMA, INSPECT_SCHEMA

__all__ = [
    "Artifact",
    "ArtifactKind",
    "ReportStatus",
    "DataSource",
    "RunContext",
    "detect_data_prefix",
    "inspect_payload",
    "inspect_run",
    "resolve_result_root",
    "resolve_data_source",
]

ReportStatus = Literal["running", "completed", "failed", "stopped"]
ArtifactKind = Literal[
    "report",
    "log",
    "pao_log",
    "input_snapshot",
    "pao_model",
    "steps",
    "eigen",
    "bands",
    "bands_projection",
    "dos",
    "pdos",
    "optics",
    "pao_bands",
    "pao_eigen",
    "pao_dos",
    "pao_pdos",
    "pao_pdos_manifest",
    "pao_eps",
    "pao_sigma",
    "pao_derived",
    "pao_jdos",
    "pao_emissivity",
    "pao_emist",
    "pao_transport",
    "pao_sigma_dc",
    "pao_hall",
    "pao_nernst",
    "pao_mobility",
    "pao_pbands",
    "pao_bocc",
    "pao_berry",
    "pao_chern",
    "pao_wilson",
    "pao_weyl",
    "pao_hall_ac",
    "pao_polarization",
    "epc_phonon_spectrum",
    "epc_phonon_spectrum_connected",
    "epc_phonon_dos",
    "epc_phonon_dos_projected",
    "epc_phonon_thermal",
    "epc_alpha2f",
    "epc_total_lambda",
    "epc_mode_coupling",
    "epc_electron_self_energy",
    "epc_sc_mad",
    "epc_sc_mcmillan",
    "epc_sc_eliashberg",
    "epc_sc_eliashberg_search",
    "epc_sc_eliashberg_gap",
    "other",
]

_REPORT_STATUSES = frozenset({"running", "completed", "failed", "stopped"})
_NON_RESULT_SUFFIX_KINDS: tuple[tuple[str, ArtifactKind], ...] = (
    (".input.toml", "input_snapshot"),
    (".pao.json", "pao_model"),
    (".pao.log", "pao_log"),
    (".steps", "steps"),
    (".log", "log"),
)

_KIND_SUFFIXES: dict[ArtifactKind, str] = {
    "eigen": ".eigen.dat",
    "bands": ".bands.dat",
    "bands_projection": ".bands.proj.dat",
    "dos": ".dos.dat",
    "pdos": ".pdos.dat",
    "optics": ".optics.dat",
    "pao_bands": ".pao.bands.dat",
    "pao_eigen": ".pao.bands.eigen.dat",
    "pao_dos": ".pao.dos.dat",
    "pao_pdos": ".pao.pdos.dat",
    "pao_pdos_manifest": ".pao.pdos.columns.tsv",
    "pao_eps": ".pao.eps.dat",
    "pao_sigma": ".pao.sigma.dat",
    "pao_derived": ".pao.derived.dat",
    "pao_jdos": ".pao.jdos.dat",
    "pao_emissivity": ".pao.emissivity.dat",
    "pao_emist": ".pao.emist.dat",
    "pao_transport": ".pao.transport.dat",
    "pao_sigma_dc": ".pao.sigma_dc.dat",
    "pao_hall": ".pao.hall.dat",
    "pao_nernst": ".pao.nernst.dat",
    "pao_mobility": ".pao.mobility.dat",
    "pao_pbands": ".pao.pbands.dat",
    "pao_bocc": ".pao.bocc.dat",
    "pao_berry": ".pao.berry.dat",
    "pao_chern": ".pao.chern.dat",
    "pao_wilson": ".pao.wilson.dat",
    "pao_weyl": ".pao.weyl.dat",
    "pao_hall_ac": ".pao.hall.ac.dat",
    "pao_polarization": ".pao.polarization.dat",
}

_SUFFIX_KINDS: tuple[tuple[str, ArtifactKind], ...] = tuple(
    sorted(
        [
            *_NON_RESULT_SUFFIX_KINDS,
            *((suffix, kind) for kind, suffix in _KIND_SUFFIXES.items()),
        ],
        key=lambda item: len(item[0]),
        reverse=True,
    )
)

_PREFIX_SUFFIXES = tuple(
    sorted(
        {*_KIND_SUFFIXES.values(), *(suffix for suffix, _kind in _SUFFIX_KINDS), ".json"},
        key=len,
        reverse=True,
    )
)

_CONTROL = vocabulary.canonical_name("", "CTRL")
_PREFIX = vocabulary.canonical_name(_CONTROL, "PREFIX")
_OUTDIR = vocabulary.canonical_name(_CONTROL, "OUTDIR")


@dataclass(frozen=True)
class Artifact:
    """One artifact declared by an ARES report."""

    kind: ArtifactKind
    path: Path
    exists: bool


@dataclass(frozen=True)
class RunContext:
    """Resolved location and report facts for an ARES run."""

    directory: Path
    config: Path
    report: Path
    prefix: str
    outdir: Path
    calculation: str
    status: ReportStatus
    converged: bool | None
    artifacts: tuple[Artifact, ...]
    nkpoints: int | None
    nbands: int | None
    nspin: int | None
    fermi_energy_ha: float | None


@dataclass(frozen=True)
class DataSource:
    """Resolved data artifact for a post-processing command."""

    directory: Path
    config: Path | None
    prefix: str
    outdir: Path
    report: Path | None
    fermi_energy_ha: float | None
    artifact: Path


@dataclass(frozen=True)
class ResultRoot:
    """Resolved output location without selecting one artifact file."""

    directory: Path
    config: Path | None
    prefix: str
    outdir: Path
    report: Path | None
    fermi_energy_ha: float | None
    document: Mapping[str, object] | None


def resolve_result_root(
    directory: str | Path = ".",
    *,
    config: str | Path | None = None,
    prefix: str | None = None,
    outdir: str | None = None,
) -> ResultRoot:
    """Resolve an output directory/prefix from an input configuration."""

    directory_path = Path(directory).resolve()
    config_path = (
        (directory_path / "ares.toml").resolve() if config is None else Path(config).resolve()
    )
    config_exists = config_path.is_file()
    if config is not None and not config_exists:
        load_config(config_path)

    document: Mapping[str, object] | None = None
    prefix_value: str | None = None
    outdir_path: Path | None = None
    if config_exists:
        from ares_tools.ares.input_state import effective_input_document, load_input_state

        state = load_input_state(config_path)
        document = effective_input_document(state)
        control = document.get(_CONTROL, {})
        if not isinstance(control, Mapping):
            raise InputError(
                f"configuration file {config_path}: field {_CONTROL!r} must be a table"
            )
        prefix_value = (
            _nonempty_override("prefix", prefix)
            if prefix is not None
            else _config_text(control, _PREFIX, "ares", config_path)
        )
        outdir_value = (
            _nonempty_override("outdir", outdir)
            if outdir is not None
            else _config_text(control, _OUTDIR, "./", config_path)
        )
        outdir_path = _resolve_relative(outdir_value, config_path.parent)
    else:
        if prefix is not None:
            prefix_value = _nonempty_override("prefix", prefix)
        if outdir is not None:
            outdir_path = _resolve_relative(
                _nonempty_override("outdir", outdir),
                directory_path,
            )
    if prefix_value is None or outdir_path is None:
        raise ArtifactError(
            "cannot locate ARES output without an input configuration or prefix/outdir",
            hint="pass --dir with ares.toml, or pass --prefix and --outdir",
        )
    base = config_path.parent if config_exists else directory_path
    report_path = (outdir_path / f"{prefix_value}.json").resolve()
    _artifacts, fermi = _optional_report(report_path, base)
    return ResultRoot(
        directory=directory_path,
        config=config_path if config_exists else None,
        prefix=prefix_value,
        outdir=outdir_path,
        report=report_path if report_path.is_file() else None,
        fermi_energy_ha=fermi,
        document=document,
    )


def inspect_run(
    directory: str | Path = ".",
    *,
    config: str | Path | None = None,
    prefix: str | None = None,
    outdir: str | None = None,
) -> RunContext:
    """Resolve a run directory, read its ARES report, and discover artifacts."""

    directory_path = Path(directory).resolve()
    config_path = (
        (directory_path / "ares.toml").resolve() if config is None else Path(config).resolve()
    )
    document = load_config(config_path)
    control = document.get(_CONTROL, {})
    if not isinstance(control, Mapping):
        raise InputError(f"configuration file {config_path}: field {_CONTROL!r} must be a table")

    prefix_value = (
        _nonempty_override("prefix", prefix)
        if prefix is not None
        else _config_text(control, _PREFIX, "ares", config_path)
    )
    outdir_value = (
        _nonempty_override("outdir", outdir)
        if outdir is not None
        else _config_text(control, _OUTDIR, "./", config_path)
    )
    outdir_path = _resolve_relative(outdir_value, config_path.parent)
    report_path = (outdir_path / f"{prefix_value}.json").resolve()

    report = _read_report(report_path)
    calculation, status, converged, raw_artifacts = _validate_report(report, report_path)
    nkpoints, nbands, nspin = _report_counts(report)
    fermi_energy_ha = _report_fermi_energy_ha(report)
    artifacts = _discover_artifacts(raw_artifacts, config_path.parent, report_path)

    return RunContext(
        directory=directory_path,
        config=config_path,
        report=report_path,
        prefix=prefix_value,
        outdir=outdir_path,
        calculation=calculation,
        status=status,
        converged=converged,
        artifacts=artifacts,
        nkpoints=nkpoints,
        nbands=nbands,
        nspin=nspin,
        fermi_energy_ha=fermi_energy_ha,
    )


def detect_data_prefix(
    directory: str | Path = ".",
    *,
    config: str | Path | None = None,
    outdir: str | Path | None = None,
) -> tuple[str | None, tuple[str, ...]]:
    """Detect a prefix from config first, otherwise from result files in a directory.

    Returns ``(prefix, ())`` when unique, ``(None, candidates)`` when multiple
    prefixes are present, and ``(None, ())`` when no prefix can be identified.
    """

    directory_path = Path(directory).resolve()
    config_path = (
        (directory_path / "ares.toml").resolve() if config is None else Path(config).resolve()
    )
    if config_path.is_file():
        try:
            document = load_config(config_path)
        except AresToolsError:
            pass
        else:
            control = document.get(_CONTROL, {})
            if isinstance(control, Mapping):
                try:
                    return _config_text(control, _PREFIX, "ares", config_path), ()
                except InputError:
                    pass

    search_dir = directory_path
    if outdir is not None:
        try:
            search_dir = _resolve_relative(
                _nonempty_override("outdir", str(outdir)),
                directory_path,
            )
        except InputError:
            return None, ()
    if not search_dir.is_dir():
        return None, ()

    prefixes: set[str] = set()
    for path in search_dir.iterdir():
        if not path.is_file():
            continue
        name = path.name
        for suffix in _PREFIX_SUFFIXES:
            if name.lower().endswith(suffix.lower()):
                prefix = name[: -len(suffix)]
                if prefix:
                    prefixes.add(prefix)
                break
    if len(prefixes) == 1:
        return next(iter(prefixes)), ()
    if len(prefixes) > 1:
        return None, tuple(sorted(prefixes))
    return None, ()


def resolve_data_source(
    directory: str | Path = ".",
    *,
    config: str | Path | None = None,
    prefix: str | None = None,
    outdir: str | None = None,
    file: str | Path | None = None,
    kinds: Sequence[ArtifactKind],
    fixed_files: Mapping[ArtifactKind, str] | None = None,
) -> DataSource:
    """Resolve a data artifact by config, outdir search, or explicit file."""

    if not kinds:
        raise InputError("at least one artifact kind is required")
    if fixed_files is not None:
        return _resolve_fixed_source(
            directory,
            file=file,
            kinds=kinds,
            fixed_files=fixed_files,
        )
    directory_path = Path(directory).resolve()
    config_path = (
        (directory_path / "ares.toml").resolve() if config is None else Path(config).resolve()
    )
    config_exists = config_path.is_file()
    if config is not None and not config_exists:
        load_config(config_path)

    prefix_value: str | None = None
    outdir_path: Path | None = None
    if config_exists:
        from ares_tools.ares.input_state import effective_input_document, load_input_state

        state = load_input_state(config_path)
        document = effective_input_document(state)
        control = document.get(_CONTROL, {})
        if not isinstance(control, Mapping):
            raise InputError(
                f"configuration file {config_path}: field {_CONTROL!r} must be a table"
            )
        prefix_value = (
            _nonempty_override("prefix", prefix)
            if prefix is not None
            else _config_text(control, _PREFIX, "ares", config_path)
        )
        outdir_value = (
            _nonempty_override("outdir", outdir)
            if outdir is not None
            else _config_text(control, _OUTDIR, "./", config_path)
        )
        outdir_path = _resolve_relative(outdir_value, config_path.parent)
    else:
        if prefix is not None:
            prefix_value = _nonempty_override("prefix", prefix)
        if outdir is not None:
            outdir_path = _resolve_relative(
                _nonempty_override("outdir", outdir),
                directory_path,
            )

    base = config_path.parent if config_exists else directory_path
    if file is not None:
        artifact = Path(file).resolve()
        if not artifact.is_file():
            raise ArtifactError(
                f"data artifact not found: {artifact}",
                hint="check the explicit --file path",
            )
        file_prefix = (
            _nonempty_override("prefix", prefix)
            if prefix is not None
            else _prefix_from_artifact_name(artifact)
        )
        file_outdir = (
            _resolve_relative(_nonempty_override("outdir", outdir), base)
            if outdir is not None
            else artifact.parent
        )
        report_path = (file_outdir / f"{file_prefix}.json").resolve()
        _artifacts, fermi = _optional_report(report_path, file_outdir)
        return DataSource(
            directory=directory_path,
            config=config_path if config_exists else None,
            prefix=file_prefix,
            outdir=file_outdir,
            report=report_path if report_path.is_file() else None,
            fermi_energy_ha=fermi,
            artifact=artifact,
        )

    if outdir_path is None:
        raise ArtifactError(
            "cannot locate ARES output without an input configuration or --outdir",
            hint="pass --outdir, --prefix with --outdir, or --file",
        )

    if prefix_value is None:
        prefix_value, artifact = _search_outdir(outdir_path, kinds)
        report_path = (outdir_path / f"{prefix_value}.json").resolve()
        artifacts, fermi = _optional_report(report_path, base)
        selected = _select_report_artifact(artifacts, kinds)
        if selected is not None:
            artifact = selected
        return DataSource(
            directory=directory_path,
            config=config_path if config_exists else None,
            prefix=prefix_value,
            outdir=outdir_path,
            report=report_path if report_path.is_file() else None,
            fermi_energy_ha=fermi,
            artifact=artifact,
        )

    report_path = (outdir_path / f"{prefix_value}.json").resolve()
    artifacts, fermi = _optional_report(report_path, base)
    artifact = _select_report_artifact(artifacts, kinds)
    if artifact is None:
        artifact = _canonical_artifact(outdir_path, prefix_value, kinds)
    if artifact is None:
        names = " or ".join(kinds)
        raise ArtifactError(
            f"no available {names} artifact for prefix {prefix_value!r} in {outdir_path}",
            hint="check --prefix/--outdir, pass --file, or inspect the report",
        )
    return DataSource(
        directory=directory_path,
        config=config_path if config_exists else None,
        prefix=prefix_value,
        outdir=outdir_path,
        report=report_path if report_path.is_file() else None,
        fermi_energy_ha=fermi,
        artifact=artifact,
    )


def _resolve_fixed_source(
    directory: str | Path,
    *,
    file: str | Path | None,
    kinds: Sequence[ArtifactKind],
    fixed_files: Mapping[ArtifactKind, str],
) -> DataSource:
    """Resolve an EPC-style result that uses a fixed filename, not a prefix."""

    directory_path = Path(directory).resolve()
    if file is not None:
        artifact = Path(file).resolve()
        if not artifact.is_file():
            raise ArtifactError(
                f"data artifact not found: {artifact}",
                hint="check the explicit --file path",
            )
        return DataSource(
            directory=directory_path,
            config=None,
            prefix="",
            outdir=artifact.parent,
            report=None,
            fermi_energy_ha=None,
            artifact=artifact,
        )
    if not directory_path.is_dir():
        raise ArtifactError(
            f"EPC result directory not found: {directory_path}",
            hint="check --dir",
        )
    for kind in kinds:
        name = fixed_files.get(kind)
        if name is None:
            raise InputError(f"unsupported fixed result kind: {kind}")
        candidate = (directory_path / name).resolve()
        if candidate.is_file():
            return DataSource(
                directory=directory_path,
                config=None,
                prefix="",
                outdir=directory_path,
                report=None,
                fermi_energy_ha=None,
                artifact=candidate,
            )
    names = " or ".join(fixed_files[kind] for kind in kinds if kind in fixed_files)
    raise ArtifactError(
        f"no {names} artifact found in {directory_path}",
        hint="check --dir or pass --file",
    )


def _optional_report(
    report_path: Path,
    base: Path,
) -> tuple[tuple[Artifact, ...], float | None]:
    if not report_path.is_file():
        return (), None
    document = _read_report(report_path)
    _calculation, _status, _converged, raw_artifacts = _validate_report(
        document,
        report_path,
    )
    return (
        _discover_artifacts(raw_artifacts, base, report_path),
        _report_fermi_energy_ha(document),
    )


def _select_report_artifact(
    artifacts: Sequence[Artifact],
    kinds: Sequence[ArtifactKind],
) -> Path | None:
    for kind in kinds:
        for artifact in artifacts:
            if artifact.kind == kind and artifact.exists:
                return artifact.path
    return None


def _canonical_artifact(
    outdir: Path,
    prefix: str,
    kinds: Sequence[ArtifactKind],
) -> Path | None:
    for kind in kinds:
        suffix = _KIND_SUFFIXES.get(kind)
        if suffix is None:
            raise InputError(f"unsupported data artifact kind: {kind}")
        artifact = (outdir / f"{prefix}{suffix}").resolve()
        if artifact.is_file():
            return artifact
    return None


def _search_outdir(
    outdir: Path,
    kinds: Sequence[ArtifactKind],
) -> tuple[str, Path]:
    if not outdir.is_dir():
        raise ArtifactError(
            f"ARES output directory not found: {outdir}",
            hint="check --outdir",
        )
    for kind in kinds:
        suffix = _KIND_SUFFIXES.get(kind)
        if suffix is None:
            raise InputError(f"unsupported data artifact kind: {kind}")
        matches: dict[str, Path] = {}
        for path in sorted(outdir.iterdir()):
            if not path.is_file() or not path.name.lower().endswith(suffix.lower()):
                continue
            prefix = path.name[: -len(suffix)]
            if prefix:
                matches.setdefault(prefix, path)
        if matches:
            if len(matches) > 1:
                names = ", ".join(sorted(matches))
                raise ArtifactError(
                    f"multiple prefixes found in {outdir} for {kind}: {names}",
                    hint="re-run with --prefix PREFIX or pass --file",
                )
            prefix, path = next(iter(matches.items()))
            return prefix, path.resolve()
    names = " or ".join(kinds)
    raise ArtifactError(
        f"no {names} artifact found in {outdir}",
        hint="check --outdir, specify --prefix, or pass --file",
    )


def _prefix_from_artifact_name(path: Path) -> str:
    name = path.name
    for suffix in sorted(set(_KIND_SUFFIXES.values()), key=len, reverse=True):
        if name.lower().endswith(suffix.lower()):
            prefix = name[: -len(suffix)]
            if prefix:
                return prefix
    return path.stem or "ares"


def inspect_payload(context: RunContext) -> dict[str, object]:
    """Return the stable JSON schema 1 document for ``inspect``."""

    return {
        "schema": INSPECT_SCHEMA,
        "directory": str(context.directory),
        "config": str(context.config),
        "report": str(context.report),
        "calculation": context.calculation,
        "status": context.status,
        "converged": context.converged,
        "prefix": context.prefix,
        "outdir": str(context.outdir),
        "nkpoints": context.nkpoints,
        "nbands": context.nbands,
        "nspin": context.nspin,
        "artifacts": [
            {
                "kind": artifact.kind,
                "path": str(artifact.path),
                "exists": artifact.exists,
            }
            for artifact in context.artifacts
        ],
    }


def _config_text(
    control: Mapping[str, object],
    key: str,
    default: str,
    config_path: Path,
) -> str:
    value = control.get(key, default)
    if not isinstance(value, str) or not value:
        field = f"{_CONTROL}.{key}"
        raise InputError(
            f"configuration file {config_path}: field {field!r} must be a non-empty string"
        )
    return value


def _nonempty_override(name: str, value: str) -> str:
    if not isinstance(value, str) or not value:
        raise InputError(f"{name} override must be a non-empty string")
    return value


def _resolve_relative(value: str, base: Path) -> Path:
    candidate = Path(value)
    return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()


def _read_report(path: Path) -> Mapping[str, object]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise ArtifactError(
            f"ARES report not found: {path}",
            hint="check --dir, --config, --prefix, and --outdir",
        ) from error
    except UnicodeDecodeError as error:
        raise ArtifactError(
            f"ARES report {path} is not valid UTF-8",
            hint="check that the report was written by ARES as UTF-8 JSON",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read ARES report {path}: {detail}",
            hint="check that the report is readable",
        ) from error

    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise _report_error(path, f"invalid JSON: {error}") from error
    if not isinstance(document, dict):
        raise _report_error(path, "expected a JSON object")
    return document


def _validate_report(
    document: Mapping[str, object],
    path: Path,
) -> tuple[str, ReportStatus, bool | None, list[str]]:
    if "schema" not in document:
        raise _report_error(path, "missing required field 'schema'")
    schema = document["schema"]
    if isinstance(schema, bool) or not isinstance(schema, int):
        raise _report_error(path, "field 'schema' must be an integer")
    if schema != ARES_REPORT_SCHEMA:
        raise _report_error(
            path,
            f"unsupported schema {schema}; supported schema is {ARES_REPORT_SCHEMA}",
        )

    if "calculation" not in document:
        raise _report_error(path, "missing required field 'calculation'")
    calculation = document["calculation"]
    if not isinstance(calculation, str) or not calculation:
        raise _report_error(path, "field 'calculation' must be a non-empty string")

    if "status" not in document:
        raise _report_error(path, "missing required field 'status'")
    status_value = document["status"]
    if not isinstance(status_value, str) or status_value not in _REPORT_STATUSES:
        allowed = ", ".join(sorted(_REPORT_STATUSES))
        raise _report_error(path, f"field 'status' must be one of: {allowed}")
    status = cast(ReportStatus, status_value)

    if "summary" not in document:
        raise _report_error(path, "missing required field 'summary'")
    summary = document["summary"]
    if not isinstance(summary, Mapping):
        raise _report_error(path, "field 'summary' must be an object")
    if "converged" not in summary:
        raise _report_error(path, "missing required field 'summary.converged'")
    converged = summary["converged"]
    if converged is not None and not isinstance(converged, bool):
        raise _report_error(path, "field 'summary.converged' must be a boolean or null")

    if "artifacts" not in document:
        raise _report_error(path, "missing required field 'artifacts'")
    raw_artifacts = document["artifacts"]
    if not isinstance(raw_artifacts, list):
        raise _report_error(path, "field 'artifacts' must be an array of path strings")
    artifacts: list[str] = []
    for index, raw in enumerate(raw_artifacts):
        if not isinstance(raw, str) or not raw:
            raise _report_error(
                path,
                f"field 'artifacts[{index}]' must be a non-empty path string",
            )
        artifacts.append(raw)

    return calculation, status, converged, artifacts


def _report_error(path: Path, message: str) -> ArtifactError:
    return ArtifactError(f"ARES report {path}: {message}")


def _report_counts(
    document: Mapping[str, object],
) -> tuple[int | None, int | None, int | None]:
    system = document.get("system")
    if not isinstance(system, Mapping):
        return None, None, None

    nkpoints = None
    basis = system.get("basis")
    if isinstance(basis, Mapping):
        nkpoints = _optional_count(basis.get("kpoints"))

    nbands = _optional_count(system.get("bands"))

    nspin = None
    electronic = system.get("electronic")
    if isinstance(electronic, Mapping):
        nspin = _optional_count(electronic.get("nspin"))

    return nkpoints, nbands, nspin


def _optional_count(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _report_fermi_energy_ha(document: Mapping[str, object]) -> float | None:
    summary = document.get("summary")
    if not isinstance(summary, Mapping):
        return None
    value = summary.get("fermi_energy_ha")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    fermi = float(value)
    if not math.isfinite(fermi):
        return None
    return fermi


def _discover_artifacts(
    raw_artifacts: list[str],
    base: Path,
    report_path: Path,
) -> tuple[Artifact, ...]:
    artifacts: list[Artifact] = []
    for raw in raw_artifacts:
        candidate = Path(raw)
        path = candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()
        artifacts.append(
            Artifact(
                kind=_artifact_kind(path, report_path),
                path=path,
                exists=path.exists(),
            )
        )
    return tuple(artifacts)


def _artifact_kind(path: Path, report_path: Path) -> ArtifactKind:
    if path == report_path:
        return "report"
    name = path.name.lower()
    for suffix, kind in _SUFFIX_KINDS:
        if name.endswith(suffix):
            return kind
    return "other"
