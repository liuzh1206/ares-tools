"""ARES-EPC 控制输入文件生成。"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ares_tools.ares.config import load as load_config
from ares_tools.ares.input_comments import EPC_COMMENT_COLUMN, EPC_KEY_COMMENTS
from ares_tools.core.errors import FileIOError, InputError, UsageError
from ares_tools.core.fs import write_text

__all__ = [
    "EPC_INPUT_KEYS",
    "EPC_FEATURE_DEFAULTS",
    "EPC_KEY_COMMENTS",
    "EPC_METHOD_DEFAULTS",
    "EPC_PROFILE_DEFAULTS",
    "EpcInput",
    "apply_epc_defaults",
    "build_epc_input",
    "default_epc_method",
    "default_epc_output",
    "epc_input_summary",
]

# Mirrors ARES-EPC 10eba0bd (v1.0.0) src/inputKeys.h; keep this list in sync when bumping
# the ARES-EPC reference.
EPC_INPUT_KEYS = (
    "calcType",
    "calcMethod",
    "calcRun",
    "structFile",
    "elementsName",
    "findPrimitiveCell",
    "idealizeStructure",
    "dftCode",
    "dftForceFile",
    "usePolarLongRange",
    "polarDataFile",
    "bornChargeSumRule",
    "superMatrix",
    "useCentralDiff",
    "forceExplicitMinusDisplacement",
    "useSymmetry",
    "useTimeReversalSymmetry",
    "projectEpcSiteSymmetryBandRange",
    "symTolerance",
    "kMesh",
    "qMesh",
    "dispAmplitude",
    "dispDirection",
    "acousticSumRule",
    "scfKPointsMode",
    "qMeshFine",
    "qMeshFineShift",
    "minPhononFreq",
    "calcPhononThermal",
    "phononTemperatureRangeK",
    "calcPhononDos",
    "phononDosRangeTHz",
    "calcPhononSpectrum",
    "highSymmetryPathPointsFrac",
    "highSymmetryPathPointsSymbol",
    "phononDosSmearingWidthTHz",
    "alpha2FSmearingWidthTHz",
    "restart",
    "checkProjectability",
    "projectabilityTolerance",
    "elphBandRange",
    "elphWfcSource",
    "elphWfcKPoints",
    "phononSelfEnergyMethod",
    "phononSelfEnergyEtaEV",
    "electronSelfEnergyEtaEV",
    "phononSelfEnergyDoubleDeltaSmearingEV",
    "writeCartesianElph",
    "saveElphMatrix",
    "calcElphLambda",
    "calcElphAlpha2F",
    "alpha2FRangeTHz",
    "calcElphPhononSelfEnergy",
    "elphTemperatureRangeK",
    "calcElphElectronSelfEnergy",
    "scMuStar",
    "scAlpha2FFile",
    "scLambdaTotalFile",
    "scEliashbergSourceTemperatureK",
    "scEliashbergSourceBroadeningEV",
    "scEliashbergPhononCutoffFactor",
    "scEliashbergCoulombCutoffFactor",
    "scEliashbergMaxMatsubaraPoints",
    "scEliashbergMaxIterations",
    "scEliashbergMixing",
    "scEliashbergTolerance",
    "scEliashbergTcToleranceK",
    "scEliashbergTcSearch",
    "scEliashbergTemperatureRangeK",
    "verbosity",
    "saveForceConstants",
    "saveDynamicMatrix",
    "savePhononFreq",
    "savePhononEigvec",
    "qParallel",
    "kParallel",
    "uvParallel",
    "maxNodeMemoryGiB",
    "nonDiagonalWaveCacheMiB",
    "nonDiagonalRotationCacheMiB",
    "pawProjectorCacheMiB",
    "pawLeftBatchMiB",
    "gParallelHdf5TaskChunkSize",
    "uvHdf5WriterMaxBlocksPerChunk",
    "uvHdf5WriterMaxPackedMiBPerRank",
    "uvHdf5MatrixChunkRows",
    "supercellUvBandBlockMemoryMiB",
    "dumpPawEpcTerms",
)

EPC_CALC_TYPES = ("phonon", "elph", "superconductor")
EPC_METHODS = {
    "phonon": ("nondiagonal", "diagonal"),
    "elph": ("nondiagonal", "diagonal"),
    "superconductor": ("MAD", "McMillan", "Eliashberg"),
}
EPC_CALC_RUNS = ("preprocess", "postprocess")
_DEFAULT_METHODS = {
    "phonon": "nondiagonal",
    "elph": "nondiagonal",
    "superconductor": "MAD",
}
_DEFAULT_OUTPUTS = {
    "phonon": "phonon.in",
    "elph": "elph.in",
    "superconductor": "superconduct.in",
}
_RESERVED_KEYS = frozenset(
    {
        "calcType",
        "calcMethod",
        "calcRun",
        "structFile",
        "dftCode",
        "qMesh",
        "kMesh",
        "superMatrix",
    }
)

_EPC_ELPH_SELFENERGY_DEFAULTS = MappingProxyType(
    {
        "phononSelfEnergyMethod": "double-delta",
        "phononSelfEnergyDoubleDeltaSmearingEV": [0.05, 0.50, 0.05],
        "minPhononFreq": 1e-5,
    }
)
EPC_FEATURE_DEFAULTS = MappingProxyType(
    {
        "calcPhononThermal": MappingProxyType(
            {
                "phononTemperatureRangeK": [0.0, 1000.0, 10.0],
                "minPhononFreq": 1e-5,
            }
        ),
        "calcPhononDos": MappingProxyType(
            {
                "phononDosRangeTHz": "auto",
                "minPhononFreq": 1e-5,
            }
        ),
        "calcPhononSpectrum": MappingProxyType({}),
        "calcElphLambda": _EPC_ELPH_SELFENERGY_DEFAULTS,
        "calcElphAlpha2F": MappingProxyType(
            {
                **_EPC_ELPH_SELFENERGY_DEFAULTS,
                "alpha2FRangeTHz": "auto",
            }
        ),
        "calcElphPhononSelfEnergy": _EPC_ELPH_SELFENERGY_DEFAULTS,
        "calcElphElectronSelfEnergy": MappingProxyType(
            {
                "electronSelfEnergyEtaEV": 0.05,
                "elphTemperatureRangeK": [50.0, 300.0, 50.0],
                "minPhononFreq": 1e-5,
            }
        ),
    }
)
EPC_METHOD_DEFAULTS = MappingProxyType(
    {
        "Eliashberg": MappingProxyType(
            {
                "scEliashbergPhononCutoffFactor": 40.0,
                "scEliashbergMaxMatsubaraPoints": 40000,
                "scEliashbergMaxIterations": 500,
                "scEliashbergTcSearch": True,
                "scEliashbergMixing": 0.7,
                "scEliashbergTolerance": 1e-10,
                "scEliashbergTcToleranceK": 0.1,
            }
        )
    }
)

_EPC_PHONON_COMMON_DEFAULTS = MappingProxyType(
    {
        "useCentralDiff": True,
        "forceExplicitMinusDisplacement": True,
        "useSymmetry": True,
        "useTimeReversalSymmetry": True,
        "symTolerance": 1e-5,
        "acousticSumRule": "simple",
        "scfKPointsMode": "folded",
        "minPhononFreq": 1e-5,
        "saveForceConstants": True,
        "savePhononFreq": True,
    }
)
_EPC_ELPH_COMMON_DEFAULTS = MappingProxyType(
    {
        "elphBandRange": "all",
        "elphWfcSource": "nscf",
        "elphWfcKPoints": "full",
        "checkProjectability": True,
        "saveElphMatrix": True,
    }
)
_EPC_PHONON_FEATURE_DEFAULTS = MappingProxyType(
    {
        "calcPhononThermal": True,
        "calcPhononDos": True,
        "calcPhononSpectrum": True,
    }
)
_EPC_ELPH_FEATURE_DEFAULTS = MappingProxyType(
    {
        "calcElphLambda": True,
        "calcElphAlpha2F": True,
        "calcElphPhononSelfEnergy": True,
    }
)
EPC_PROFILE_DEFAULTS = MappingProxyType(
    {
        "phonon": MappingProxyType(
            {
                **_EPC_PHONON_COMMON_DEFAULTS,
                "dispAmplitude": 0.01,
                **_EPC_PHONON_FEATURE_DEFAULTS,
            }
        ),
        "elph": MappingProxyType(
            {
                **_EPC_PHONON_COMMON_DEFAULTS,
                "dispAmplitude": 0.001,
                **_EPC_ELPH_COMMON_DEFAULTS,
                **_EPC_ELPH_FEATURE_DEFAULTS,
            }
        ),
        "superconductor": MappingProxyType(
            {
                "scMuStar": 0.10,
                "scAlpha2FFile": "elph_alpha2f.dat",
                "scLambdaTotalFile": "elph_total_lambda.yaml",
            }
        ),
    }
)


def _raw_scalar(value: str) -> str:
    return value.strip().strip('"').strip("'")


def _parse_epc_entries(text: str, source: Path) -> list[tuple[str, str]]:
    lines: list[str] = []
    for raw_line in text.splitlines():
        line = _strip_epc_comment(raw_line)
        if not line or line[0] == "/":
            continue
        lines.append(line)

    entries: list[tuple[str, str]] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if "=" not in line:
            raise InputError(
                f"{source}: invalid ARES-EPC input: expected key = value, got {line!r}"
            )
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not value:
            raise InputError(f"{source}: invalid ARES-EPC input: empty key or value in {line!r}")
        index += 1
        while index < len(lines) and "=" not in lines[index]:
            value = f"{value} {lines[index].strip()}".strip()
            index += 1
        entries.append((key, value))
    return entries


def _strip_epc_comment(line: str) -> str:
    """Remove ARES-EPC inline ``#``/``!`` comments and surrounding whitespace."""

    end = len(line)
    for marker in ("#", "!"):
        position = line.find(marker)
        if position != -1 and position < end:
            end = position
    return line[:end].strip()


def _feature_enabled(value: str | None) -> bool:
    return value is not None and _raw_scalar(value).lower() in {"true", "1"}


def apply_epc_defaults(input_file: EpcInput) -> None:
    """Fill missing basic parameters for enabled EPC features/methods."""

    values = input_file.values
    for feature, defaults in EPC_FEATURE_DEFAULTS.items():
        if not _feature_enabled(values.get(feature)):
            continue
        for key, value in defaults.items():
            if key not in values:
                input_file._set_raw(key, _render_value(key, deepcopy(value)))
    method = values.get("calcMethod")
    if method is not None:
        method_lower = _raw_scalar(method).lower()
        method_defaults = next(
            (
                defaults
                for key_name, defaults in EPC_METHOD_DEFAULTS.items()
                if key_name.lower() == method_lower
            ),
            {},
        )
        for key, value in method_defaults.items():
            if key not in values:
                input_file._set_raw(key, _render_value(key, deepcopy(value)))
    if (
        (
            _feature_enabled(values.get("calcPhononThermal"))
            or _feature_enabled(values.get("calcPhononDos"))
        )
        and "qMeshFine" not in values
        and "qMesh" in values
    ):
        input_file._set_raw("qMeshFine", values["qMesh"])


@dataclass
class EpcInput:
    """Ordered ARES-EPC key/value input."""

    values: dict[str, str] = field(default_factory=dict)

    def set(self, key: str, value: Any) -> None:
        """Set one parameter from a native Python value."""

        if key not in EPC_INPUT_KEYS:
            raise InputError(
                f"unknown ARES-EPC input key: {key}",
                hint="use a key from the ARES-EPC input reference",
            )
        self._set_raw(key, _render_value(key, value))
        apply_epc_defaults(self)

    def _set_raw(self, key: str, value: str) -> None:
        self.values[key] = value

    @classmethod
    def load(cls, path: str | Path) -> EpcInput:
        """Read an existing ARES-EPC `key = value` input."""

        source = Path(path)
        try:
            text = source.read_text(encoding="utf-8")
        except FileNotFoundError as error:
            raise FileIOError(f"ARES-EPC input not found: {source}") from error
        except UnicodeDecodeError as error:
            raise InputError(f"{source}: ARES-EPC input is not valid UTF-8") from error
        except OSError as error:
            detail = error.strerror or str(error)
            raise FileIOError(f"cannot read ARES-EPC input {source}: {detail}") from error
        instance = cls()
        for key, value in _parse_epc_entries(text, source):
            if key not in EPC_INPUT_KEYS:
                raise InputError(
                    f"{source}: unknown ARES-EPC input key: {key}",
                    hint="use a key from the ARES-EPC input reference",
                )
            instance._set_raw(key, value)
        apply_epc_defaults(instance)
        return instance

    @classmethod
    def from_ares(
        cls,
        *,
        source: str | Path | None,
        output: str | Path,
        calc_type: str,
        calc_method: str | None = None,
        calc_run: str | None = None,
        q_mesh: Sequence[int] | None = None,
        k_mesh: Sequence[int] | None = None,
        super_matrix: Sequence[int] | None = None,
        extra: Mapping[str, str] | None = None,
    ) -> EpcInput:
        """Build an EPC input from an ARES TOML source without writing it."""

        return build_epc_input(
            source=source,
            output=output,
            calc_type=calc_type,
            calc_method=calc_method,
            calc_run=calc_run,
            q_mesh=q_mesh,
            k_mesh=k_mesh,
            super_matrix=super_matrix,
            extra=extra,
        )

    @classmethod
    def from_superconductor(
        cls,
        *,
        output: str | Path,
        calc_method: str | None = None,
        extra: Mapping[str, str] | None = None,
    ) -> EpcInput:
        """Build a superconductor EPC input without a structure source."""

        return build_epc_input(
            source=None,
            output=output,
            calc_type="superconductor",
            calc_method=calc_method,
            extra=extra,
        )

    def copy(self) -> EpcInput:
        """Return an independent copy of this input."""

        return type(self)(dict(self.values))

    def render(self, *, comments: bool = True) -> str:
        """Render the input as ``key = value`` text.

        Field comments are included by default; pass ``comments=False`` for a
        plain input.
        """

        lines = ["# Generated by arestools"] if comments else []
        for key, value in self.values.items():
            line = f"{key} = {value}"
            if comments:
                comment = EPC_KEY_COMMENTS.get(key)
                if comment is not None:
                    target = max(EPC_COMMENT_COLUMN, len(line) + 1)
                    line = f"{line.ljust(target)}# {comment}"
            lines.append(line)
        return "\n".join(lines) + "\n"

    def write(
        self,
        path: str | Path,
        *,
        force: bool = False,
        dry_run: bool = False,
        comments: bool = True,
    ) -> Path:
        """Write the input atomically; existing files require ``force``.

        Pass ``comments=False`` to omit the generated header and field comments.
        """

        if str(path) == "-":
            raise UsageError(
                "EpcInput.write requires a file path",
                hint="use render() for text or write a real file path",
            )
        target = Path(path)
        if dry_run:
            if target.exists() and not force:
                raise FileIOError(
                    f"output file already exists: {target}",
                    hint="choose a different path or pass force=True to replace it",
                )
            self.render(comments=comments)
            return target
        write_text(target, self.render(comments=comments), force=force)
        return target


def default_epc_method(calc_type: str) -> str:
    """Return the conventional method for one EPC calculation type."""

    if calc_type not in _DEFAULT_METHODS:
        raise UsageError(
            f"unsupported ARES-EPC calculation type: {calc_type!r}",
            hint="choose phonon, elph, or superconductor",
        )
    return _DEFAULT_METHODS[calc_type]


def default_epc_output(calc_type: str) -> str:
    """Return the default ARES-EPC input filename."""

    if calc_type not in _DEFAULT_OUTPUTS:
        raise UsageError(
            f"unsupported ARES-EPC calculation type: {calc_type!r}",
            hint="choose phonon, elph, or superconductor",
        )
    return _DEFAULT_OUTPUTS[calc_type]


def epc_input_summary(input_file: EpcInput) -> str:
    """Return a short description of an ARES-EPC control input."""

    values = input_file.values
    calc_type = _raw_scalar(values.get("calcType", "phonon"))
    calc_method = _raw_scalar(values.get("calcMethod", "nondiagonal"))
    calc_run = _raw_scalar(values.get("calcRun", "preprocess"))
    parts = [
        f"calcType={calc_type}",
        f"calcMethod={calc_method}",
    ]
    if calc_type != "superconductor":
        parts.append(f"calcRun={calc_run}")
    features = [key for key in EPC_FEATURE_DEFAULTS if _feature_enabled(values.get(key))]
    if calc_type == "superconductor" and _feature_enabled(values.get("scEliashbergTcSearch")):
        features.append("scEliashbergTcSearch")
    if features:
        parts.append("features=" + ",".join(features))
    return ", ".join(parts)


def _epc_profile_defaults(
    calc_type: str,
    method: str,
    extra: Mapping[str, str] | None,
) -> Mapping[str, Any]:
    profile = dict(EPC_PROFILE_DEFAULTS[calc_type])
    if calc_type == "phonon" and method == "diagonal":
        profile.pop("calcPhononThermal", None)
        profile.pop("calcPhononDos", None)
    if calc_type == "elph":
        source = (extra or {}).get("elphWfcSource")
        if source is not None and _raw_scalar(source).lower() == "scf":
            profile.pop("scfKPointsMode", None)
    return profile


def _relative_path(target: Path, base: Path) -> str:
    try:
        return Path(os.path.relpath(target, base)).as_posix()
    except ValueError:
        return target.as_posix()


def build_epc_input(
    *,
    source: str | Path | None,
    output: str | Path,
    calc_type: str,
    calc_method: str | None = None,
    calc_run: str | None = None,
    q_mesh: Sequence[int] | None = None,
    k_mesh: Sequence[int] | None = None,
    super_matrix: Sequence[int] | None = None,
    extra: Mapping[str, str] | None = None,
) -> EpcInput:
    """Build an ARES-EPC input from an ARES TOML source and explicit overrides."""

    if calc_type not in EPC_CALC_TYPES:
        raise UsageError(
            f"unsupported ARES-EPC calculation type: {calc_type!r}",
            hint="choose phonon, elph, or superconductor",
        )
    allowed_methods = EPC_METHODS[calc_type]
    method = calc_method or _DEFAULT_METHODS[calc_type]
    if method not in allowed_methods:
        raise UsageError(
            f"unsupported method {method!r} for calcType={calc_type}",
            hint="choose " + ", ".join(allowed_methods),
        )

    if calc_type == "superconductor":
        if source is not None:
            raise UsageError(
                "superconductor input does not use --from; "
                "use --set for scAlpha2FFile/scLambdaTotalFile",
            )
        if calc_run is not None:
            raise UsageError("superconductor input does not use --calc-run")
        if q_mesh is not None or k_mesh is not None or super_matrix is not None:
            raise UsageError("superconductor input does not use qMesh, kMesh, or superMatrix")
        run: str | None = None
        struct_file: str | None = None
    else:
        if source is None:
            raise UsageError(
                f"--from SCF is required for calcType={calc_type}",
                hint="pass an ARES TOML input used as structFile",
            )
        source_path = Path(source).resolve()
        if not source_path.is_file():
            raise InputError(
                f"source ARES input not found: {source_path}",
                hint="check --from",
            )
        load_config(source_path)
        run = calc_run or "preprocess"
        if run not in EPC_CALC_RUNS:
            raise UsageError(
                f"unsupported --calc-run {run!r}",
                hint="choose preprocess or postprocess",
            )
        struct_file = _relative_path(source_path, Path(output).resolve().parent)
        if method == "diagonal":
            if q_mesh is not None:
                raise UsageError("qMesh is only used with nondiagonal")
            if super_matrix is None:
                raise UsageError(
                    "diagonal needs --supermatrix with 9 integers",
                    hint="pass a positive-determinant 3x3 integer matrix",
                )
            _validate_supermatrix(super_matrix)
            if k_mesh is not None and calc_type != "elph":
                raise UsageError("kMesh is only used for elph")
        else:
            if super_matrix is not None:
                raise UsageError("superMatrix is only used with diagonal")
            if q_mesh is None:
                raise UsageError(
                    "nondiagonal needs --qmesh NX NY NZ",
                    hint="pass three positive integers",
                )
            _validate_vector(q_mesh, "qMesh")
            if k_mesh is not None and calc_type != "elph":
                raise UsageError("kMesh is only used for elph")
        if k_mesh is not None:
            _validate_vector(k_mesh, "kMesh")

    input_file = EpcInput()
    input_file._set_raw("calcType", _quote(calc_type))
    input_file._set_raw("calcMethod", _quote(method))
    if run is not None:
        input_file._set_raw("calcRun", _quote(run))
    if struct_file is not None:
        input_file._set_raw("structFile", _quote(struct_file))
        input_file._set_raw("dftCode", _quote("ares"))
    if q_mesh is not None:
        input_file._set_raw("qMesh", _vector(q_mesh))
    if k_mesh is not None:
        input_file._set_raw("kMesh", _vector(k_mesh))
    if super_matrix is not None:
        input_file._set_raw("superMatrix", _vector(super_matrix))

    for key, value in _epc_profile_defaults(calc_type, method, extra).items():
        if key not in input_file.values:
            input_file._set_raw(key, _render_value(key, deepcopy(value)))

    for key, value in (extra or {}).items():
        if key not in EPC_INPUT_KEYS:
            raise InputError(
                f"unknown ARES-EPC input key: {key}",
                hint="use a key from the ARES-EPC input reference",
            )
        if key in _RESERVED_KEYS:
            raise UsageError(
                f"{key} is controlled by a dedicated option",
                hint="use the direct EPC input option instead of --set",
            )
        if "\n" in value or "\r" in value:
            raise UsageError(f"{key} value must stay on one line")
        input_file._set_raw(key, value)
    apply_epc_defaults(input_file)
    return input_file


def _validate_vector(value: Sequence[int], name: str) -> None:
    if len(value) != 3 or any(
        isinstance(item, bool) or not isinstance(item, int) for item in value
    ):
        raise UsageError(f"{name} needs three integers")
    if any(item <= 0 for item in value):
        raise UsageError(f"{name} values must be positive")


def _validate_supermatrix(value: Sequence[int]) -> None:
    if len(value) != 9 or any(
        isinstance(item, bool) or not isinstance(item, int) for item in value
    ):
        raise UsageError("superMatrix needs nine integers")
    determinant = (
        value[0] * (value[4] * value[8] - value[5] * value[7])
        - value[1] * (value[3] * value[8] - value[5] * value[6])
        + value[2] * (value[3] * value[7] - value[4] * value[6])
    )
    if determinant <= 0:
        raise UsageError("superMatrix determinant must be positive")


def _quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _vector(values: Sequence[int]) -> str:
    return "[" + ", ".join(str(item) for item in values) + "]"


def _render_value(key: str, value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise InputError(f"ARES-EPC key {key!r} must be finite")
        return str(value)
    if isinstance(value, str):
        return _quote(value)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        rendered = []
        for item in value:
            if isinstance(item, Sequence) and not isinstance(item, (str, bytes, bytearray)):
                rendered.append("[" + ", ".join(_render_scalar(key, child) for child in item) + "]")
            else:
                rendered.append(_render_scalar(key, item))
        return "[" + ", ".join(rendered) + "]"
    raise InputError(f"unsupported value type for ARES-EPC key {key!r}: {type(value).__name__}")


def _render_scalar(key: str, value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise InputError(f"ARES-EPC key {key!r} must be finite")
        return str(value)
    if isinstance(value, str):
        return _quote(value)
    raise InputError(f"unsupported value type for ARES-EPC key {key!r}: {type(value).__name__}")
