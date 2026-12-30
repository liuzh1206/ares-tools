"""Local configuration-check tests."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import toml

from ares_tools.ares import config
from ares_tools.core.errors import FileIOError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"

BASE_DOCUMENT: dict[str, object] = {
    "control": {"calculation": 0, "structure": "POSCAR"},
    "species": [{"label": "Si", "pseudo": "Si.UPF"}],
    "system": {"ecutwfc": 10.0, "ecutrho": 40.0, "vdw_correction": 0},
    "kpoints": {"mode": 0},
}


def _document() -> dict[str, object]:
    return copy.deepcopy(BASE_DOCUMENT)


def _write(tmp_path: Path, document: dict[str, object] | str) -> Path:
    path = tmp_path / "ares.toml"
    if isinstance(document, str):
        path.write_text(document, encoding="utf-8")
    else:
        path.write_text(toml.dumps(document), encoding="utf-8")
    return path


def _check(tmp_path: Path, document: dict[str, object] | str):
    return config.check_config(_write(tmp_path, document))


def _codes(issues) -> list[str]:
    return [issue.code for issue in issues]


def test_real_scf_fixture_passes():
    report = config.check_config(SCF_INPUT)

    assert report.ok
    assert report.errors == ()
    assert report.warnings == ()
    assert report.file == SCF_INPUT.resolve()


def test_valid_minimal_config_without_optional_sections(tmp_path):
    report = _check(tmp_path, BASE_DOCUMENT)
    assert report.ok
    assert report.errors == ()


def test_lowercase_names_and_enum_words_are_accepted(tmp_path):
    report = _check(
        tmp_path,
        {
            "control": {"calculation": "scf", "structure": "POSCAR"},
            "species": [{"label": "Si", "pseudo": "Si.UPF"}],
            "system": {
                "ecutwfc": 10.0,
                "ecutrho": 40.0,
                "vdw_correction": "none",
            },
            "kpoints": {"mode": "gamma"},
        },
    )

    assert report.ok
    assert report.errors == ()


def test_unknown_field_is_a_warning(tmp_path):
    document = _document()
    document["control"]["future_option"] = 1  # type: ignore[index]

    report = _check(tmp_path, document)

    assert report.ok
    assert report.errors == ()
    assert _codes(report.warnings) == ["unknown_field"]
    assert report.warnings[0].path == "control.future_option"


def test_invalid_toml_is_reported_as_invalid_input(tmp_path):
    report = _check(tmp_path, "[control\n")

    assert not report.ok
    assert _codes(report.errors) == ["invalid_input"]
    assert report.errors[0].path == "$"
    assert "invalid TOML" in report.errors[0].message


def test_vocabulary_error_is_reported_as_invalid_input(tmp_path):
    document = _document()
    document["system"]["occupations"] = 99  # type: ignore[index]

    report = _check(tmp_path, document)

    assert not report.ok
    assert _codes(report.errors) == ["invalid_input"]
    assert "unknown code 99" in report.errors[0].message


def test_missing_species_is_an_error(tmp_path):
    document = _document()
    del document["species"]

    report = _check(tmp_path, document)

    assert _codes(report.errors) == ["missing_section"]
    assert report.errors[0].path == "species"


def test_empty_species_is_an_error(tmp_path):
    document = _document()
    document["species"] = []

    report = _check(tmp_path, document)

    assert _codes(report.errors) == ["missing_section"]


@pytest.mark.parametrize(
    ("mutation", "code"),
    [
        (lambda d: d["species"][0].pop("label"), "missing_key"),
        (lambda d: d["species"][0].pop("pseudo"), "missing_key"),
        (lambda d: d["species"][0].update(label=""), "empty"),
        (lambda d: d["species"][0].update(pseudo=""), "empty"),
        (lambda d: d["species"][0].update(label=1), "invalid_type"),
        (lambda d: d["species"][0].update(pseudo=1), "invalid_type"),
        (
            lambda d: d["species"].append({"label": "Si", "pseudo": "Si2.UPF"}),
            "duplicate_label",
        ),
    ],
)
def test_species_required_and_type_rules(tmp_path, mutation, code):
    document = _document()
    mutation(document)

    report = _check(tmp_path, document)

    assert code in _codes(report.errors)


@pytest.mark.parametrize(
    ("kpoints", "code", "path"),
    [
        ({}, "missing_key", "kpoints.mode"),
        ({"mode": 1}, "missing_key", "kpoints.grid"),
        ({"mode": 1, "grid": [2, 2]}, "out_of_range", "kpoints.grid"),
        ({"mode": 1, "grid": [2, 0, 2]}, "out_of_range", "kpoints.grid[1]"),
        ({"mode": 1, "grid": [2, 2, 2], "shift": [0, 2, 0]}, "out_of_range", "kpoints.shift[1]"),
        ({"mode": 2}, "missing_key", "kpoints.spacing"),
        ({"mode": 2, "spacing": 0.2, "shift": [0, 1, 0]}, None, None),
        ({"mode": 3}, "missing_key", "kpoints.points"),
        (
            {"mode": 3, "points": [[0, 0, 0, 0.5], [0.5, 0, 0, 0.5]]},
            None,
            None,
        ),
        (
            {"mode": 3, "points": [[0, 0, 0, 0.5], [0.5, 0, 0, 0.4]]},
            "out_of_range",
            "kpoints.points",
        ),
        (
            {"mode": 3, "points": [[0, 0, 0, 0.0], [0.5, 0, 0, 1.0]]},
            "out_of_range",
            "kpoints.points[0][3]",
        ),
        ({"mode": 4}, "missing_key", "kpoints.npoints"),
        ({"mode": 4, "npoints": 2}, "missing_key", "kpoints.path"),
        (
            {"mode": 4, "npoints": 2, "path": [["G", 0, 0, 0], [0.5, 0, 0]]},
            None,
            None,
        ),
        (
            {"mode": 4, "npoints": 2, "path": [["G", 0, 0, 0]]},
            "out_of_range",
            "kpoints.path",
        ),
    ],
)
def test_kpoints_required_type_and_range_rules(tmp_path, kpoints, code, path):
    document = _document()
    document["kpoints"] = kpoints

    report = _check(tmp_path, document)

    if code is None:
        assert report.ok
    else:
        assert code in _codes(report.errors)
        assert any(issue.path == path for issue in report.errors)


def test_gamma_kpoints_reject_extra_known_fields(tmp_path):
    document = _document()
    document["kpoints"] = {"mode": 0, "grid": [2, 2, 2]}

    report = _check(tmp_path, document)

    assert "inconsistent" in _codes(report.errors)
    assert any(issue.path == "kpoints.grid" for issue in report.errors)


def test_reduced_kpoints_accepts_generators_and_float_shift(tmp_path):
    document = _document()
    document["kpoints"] = {
        "mode": 5,
        "generators": [
            [0.0, 0.125, 0.125],
            [0.125, 0.0, 0.125],
            [0.125, 0.125, 0.0],
        ],
        "shift": [0.25, 0.0, 0.5],
    }

    report = _check(tmp_path, document)

    assert report.ok
    assert report.errors == ()


@pytest.mark.parametrize(
    ("kpoints", "code", "path"),
    [
        ({"mode": 5}, "missing_key", "kpoints.generators"),
        ({"mode": 5, "generators": [[0, 0, 0], [0, 1, 0]]}, "out_of_range", "kpoints.generators"),
        (
            {"mode": 5, "generators": [[0, 0], [0, 1, 0], [0, 0, 1]]},
            "out_of_range",
            "kpoints.generators[0]",
        ),
        (
            {"mode": 5, "generators": [[0, 0, 0], [0, 1, 0], [1, 1, 0]]},
            "out_of_range",
            "kpoints.generators",
        ),
        (
            {"mode": 5, "generators": [[0, 0, 0], [0, 1, 0], [0, 0, 1]], "shift": [0, 0]},
            "out_of_range",
            "kpoints.shift",
        ),
        (
            {
                "mode": 5,
                "generators": [[0, 0, 0], [0, 1, 0], [0, 0, 1]],
                "shift": [0, float("nan"), 0],
            },
            "invalid_type",
            "kpoints.shift[1]",
        ),
        (
            {"mode": 5, "generators": [[0, 0, 0], [0, 1, 0], [0, 0, 1]], "grid": [2, 2, 2]},
            "inconsistent",
            "kpoints.grid",
        ),
    ],
)
def test_reduced_kpoints_validation(tmp_path, kpoints, code, path):
    document = _document()
    document["kpoints"] = kpoints

    report = _check(tmp_path, document)

    assert code in _codes(report.errors)
    assert any(issue.path == path for issue in report.errors)


@pytest.mark.parametrize(
    ("system", "code", "path"),
    [
        ({"ecutwfc": "ten"}, "invalid_type", "system.ecutwfc"),
        ({"ecutwfc": -1}, "out_of_range", "system.ecutwfc"),
        ({"nspin": 3}, "out_of_range", "system.nspin"),
        ({"nspin": "2"}, "invalid_type", "system.nspin"),
        ({"nbnd": -1}, "out_of_range", "system.nbnd"),
        ({"nr1": 0}, "out_of_range", "system.nr1"),
        ({"degauss": -0.1}, "out_of_range", "system.degauss"),
    ],
)
def test_system_type_and_range_rules(tmp_path, system, code, path):
    document = _document()
    document["system"].update(system)  # type: ignore[union-attr]

    report = _check(tmp_path, document)

    assert code in _codes(report.errors)
    assert any(issue.path == path for issue in report.errors)


@pytest.mark.parametrize(
    ("system", "species", "code"),
    [
        ({"lspinorb": True}, None, "inconsistent"),
        ({"nspin": 2, "lspinorb": True}, None, "inconsistent"),
        ({"nspin": 2, "noncolin": True}, None, "inconsistent"),
        ({"nspin": 2}, {"starting_magnetization": 0.2}, None),
        ({}, {"starting_magnetization": 0.2}, "inconsistent"),
        ({"nspin": 2}, {"angle1_deg": 10.0}, "inconsistent"),
        ({"nspin": 4}, {"angle1_deg": 10.0}, None),
        ({"noncolin": True}, {"starting_magnetization": 0.2}, None),
    ],
)
def test_spin_consistency(tmp_path, system, species, code):
    document = _document()
    document["system"].update(system)  # type: ignore[union-attr]
    if species:
        document["species"][0].update(species)  # type: ignore[union-attr,index]

    report = _check(tmp_path, document)

    if code is None:
        assert report.ok
    else:
        assert code in _codes(report.errors)


def test_scan_requires_libxc(tmp_path):
    document = _document()
    document["system"]["input_dft"] = "scan"  # type: ignore[index]
    report = _check(tmp_path, document)
    assert "inconsistent" in _codes(report.errors)
    assert any(issue.path == "system.input_dft" for issue in report.errors)

    document["system"]["xc_backend"] = 1  # type: ignore[index]
    assert _check(tmp_path, document).ok


def test_dftu_rule_violations(tmp_path):
    cases = [
        ({"enable": True}, "missing_key"),
        ({"enable": True, "hubbard": [{}]}, "missing_key"),
        (
            {"enable": True, "hubbard": [{"species": "Si", "orbital": "3d"}]},
            "missing_key",
        ),
        (
            {"enable": True, "hubbard": [{"species": "Si", "u": 0.1}]},
            "missing_key",
        ),
        (
            {
                "enable": True,
                "hubbard": [{"species": "Si", "orbital": "3d", "u": 0.1, "j": 0.2}],
            },
            "out_of_range",
        ),
    ]
    for dftu, code in cases:
        document = _document()
        document["advanced"] = {"dftu": dftu}
        report = _check(tmp_path, document)
        assert code in _codes(report.errors)


def test_dftu_valid_entry_passes(tmp_path):
    document = _document()
    document["advanced"] = {
        "dftu": {
            "enable": True,
            "hubbard": [{"species": "Si", "orbital": "3d", "u": 0.2, "j": 0.05}],
        }
    }

    report = _check(tmp_path, document)
    assert report.ok


def test_bands_and_nscf_kpoints_policy(tmp_path):
    document = _document()
    document["control"]["calculation"] = 1  # type: ignore[index]
    document["kpoints"] = {"mode": 0}
    report = _check(tmp_path, document)
    assert report.ok

    document = _document()
    document["control"]["calculation"] = 2  # type: ignore[index]
    document["kpoints"] = {"mode": 0}
    report = _check(tmp_path, document)
    assert "inconsistent" in _codes(report.errors)

    for calculation, kpoints in (
        (1, {"mode": 3, "points": [[0, 0, 0, 1.0]]}),
        (2, {"mode": 4, "npoints": 2, "path": [[0, 0, 0], [0.5, 0, 0]]}),
    ):
        document = _document()
        document["control"]["calculation"] = calculation  # type: ignore[index]
        document["kpoints"] = kpoints
        assert _check(tmp_path, document).ok

    document = _document()
    document["control"]["calculation"] = 2  # type: ignore[index]
    del document["kpoints"]
    report = _check(tmp_path, document)
    assert "missing_section" in _codes(report.errors)

    document = _document()
    document["control"]["calculation"] = 1  # type: ignore[index]
    del document["kpoints"]
    assert _check(tmp_path, document).ok


def test_line_kpoints_warns_outside_bands_and_nscf(tmp_path):
    document = _document()
    document["control"]["calculation"] = 3  # type: ignore[index]
    document["kpoints"] = {
        "mode": 4,
        "npoints": 2,
        "path": [[0, 0, 0], [0.5, 0, 0]],
    }
    report = _check(tmp_path, document)

    assert report.ok
    assert "unsupported_kpoints" in _codes(report.warnings)


def test_minimal_pao_input_accepts_line_bands_path(tmp_path):
    report = _check(
        tmp_path,
        {
            "control": {"prefix": "si", "outdir": "out"},
            "pao": {"pao_bands": True},
            "kpoints": {
                "mode": "line",
                "npoints": 4,
                "path": [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]],
            },
        },
    )

    assert report.ok
    assert report.errors == ()
    assert report.warnings == ()


def test_explicit_calculation_with_pao_bands_still_warns_for_line_kpoints(tmp_path):
    report = _check(
        tmp_path,
        {
            "control": {"calculation": "scf", "prefix": "si", "outdir": "out"},
            "pao": {"pao_bands": True},
            "kpoints": {
                "mode": "line",
                "npoints": 4,
                "path": [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]],
            },
        },
    )

    assert "unsupported_kpoints" in _codes(report.warnings)


def test_optics_save_eigen_is_rejected(tmp_path):
    document = _document()
    document["control"]["calculation"] = 11  # type: ignore[index]
    document["output"] = {"save_eigen": True}
    report = _check(tmp_path, document)
    assert "inconsistent" in _codes(report.errors)
    assert any(issue.path == "output.save_eigen" for issue in report.errors)

    document["output"] = {"save_eigen": False}
    assert _check(tmp_path, document).ok


def test_md_is_a_warning(tmp_path):
    document = _document()
    document["control"]["calculation"] = 7  # type: ignore[index]

    report = _check(tmp_path, document)

    assert report.ok
    assert _codes(report.warnings) == ["unsupported_task"]
    assert report.warnings[0].path == "control.calculation"


def test_check_does_not_modify_the_file(tmp_path):
    path = _write(tmp_path, BASE_DOCUMENT)
    before = path.read_bytes()
    config.check_config(path)
    assert path.read_bytes() == before


def test_missing_file_raises_file_io_error(tmp_path):
    with pytest.raises(FileIOError):
        config.check_config(tmp_path / "missing.toml")


def test_report_json_shape(tmp_path):
    report = _check(tmp_path, "[control\n")
    payload = report.as_dict()

    assert list(payload) == ["schema", "file", "ok", "errors", "warnings"]
    assert payload["schema"] == 1
    assert payload["file"] == str((tmp_path / "ares.toml").resolve())
    assert payload["ok"] is False
    assert payload["errors"][0]["code"] == "invalid_input"
    assert set(payload["errors"][0]) == {"code", "path", "message", "hint"}


def test_optics_current_fields_and_legacy_rejection(tmp_path):
    document = _document()
    document["control"]["calculation"] = 11  # type: ignore[index]
    document["optics"] = {
        "omega_max": 1.2,
        "npoints": 600,
        "broadening": 0.005,
    }
    report = _check(tmp_path, document)
    assert report.ok

    document["optics"] = {"omega_max": 0.0}
    report = _check(tmp_path, document)
    assert "out_of_range" in _codes(report.errors)

    document["optics"] = {"npoints": 1}
    report = _check(tmp_path, document)
    assert "out_of_range" in _codes(report.errors)

    document["optics"] = {"broadening": 0.0}
    report = _check(tmp_path, document)
    assert "out_of_range" in _codes(report.errors)

    document["optics"] = {"omega_max_ev": 30.0}
    report = _check(tmp_path, document)
    assert "invalid_input" in _codes(report.errors)
