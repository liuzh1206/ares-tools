"""ARES 输入词表、作用域、枚举和读写转换测试。"""

from __future__ import annotations

import copy
import subprocess
import sys

import pytest

from ares_tools.ares import vocabulary
from ares_tools.core.errors import InputError


def test_table_coverage():
    assert len(vocabulary.NAME_TABLE) == 30
    assert sum(len(pairs) for pairs in vocabulary.NAME_TABLE.values()) == 381
    assert len(vocabulary.ENUM_TABLES) == 63
    assert sum(len(pairs) for pairs in vocabulary.ENUM_TABLES.values()) == 231
    assert len(vocabulary.BOOLEAN_PATHS) == 74
    assert vocabulary.ARRAY_ENUM_PATHS == {
        "output.rho_formats",
        "output.electrostatic.quantities",
        "output.electrostatic.formats",
    }


def test_pao_names_and_enums_are_registered():
    assert vocabulary.enum_code("pao.pao_basis", "upf") == 1
    assert vocabulary.enum_code("pao.pao_shift", "projector") == 0
    assert vocabulary.enum_code("pao.pao_acbn0_restart", "save") == 1
    assert vocabulary.canonical_name("pao", "PAOTPM") == "pao_topology_mode"
    assert vocabulary.enum_code("pao.pao_basis_preset", "standard") == 1
    assert vocabulary.enum_code("pao.pao_topology_mode", "spin_hall") == 4
    assert vocabulary.enum_code("pao.pao_sparse", "save") == 1
    assert "pao.pao_hk" in vocabulary.BOOLEAN_PATHS


def test_parallel_fft_fields_are_registered():
    assert vocabulary.canonical_name("parallel", "FFTYRANKS") == "fft_y_ranks"
    assert vocabulary.canonical_name("parallel", "FFTGROUPS") == "fft_groups"
    assert vocabulary.canonical_name("parallel", "FFTSPLIT2D") == "fft_split_2d"
    assert vocabulary.uppercase_name("parallel", "fft_split_2d") == "FFTSPLIT2D"
    assert "parallel.fft_split_2d" in vocabulary.BOOLEAN_PATHS


def test_all_names_resolve_from_both_spellings():
    for scope, pairs in vocabulary.NAME_TABLE.items():
        for upper, canonical in pairs:
            assert vocabulary.canonical_name(scope, upper) == canonical
            assert vocabulary.canonical_name(scope, canonical) == canonical
            assert vocabulary.uppercase_name(scope, canonical) == upper


def test_all_enum_codes_roundtrip():
    for path, pairs in vocabulary.ENUM_TABLES.items():
        for code, word in pairs:
            assert vocabulary.enum_word(path, code) == word
            assert vocabulary.enum_code(path, word) == code


def test_normalize_accepts_both_name_spellings_and_emit_uses_uppercase():
    upper = {
        "CTRL": {
            "CALC": 2,
            "STRUCT": "ares.cell",
            "POTSRC": 2,
            "STATS": {"TIMING": 2},
        },
        "SPEC": [{"LABEL": "Si", "PSEUDO": "Si.UPF"}],
        "SYS": {
            "DFT": 1,
            "XCBACK": 0,
            "OCC": 1,
            "SMEAR": 0,
            "VDW": 2,
            "NONCOLIN": 0,
        },
        "KPTS": {"KMODE": 1, "KGRID": [4, 4, 4], "KSHIFT": [0, 0, 0]},
        "OUT": {"RHOFMT": [0, 2], "SAVEEIG": 1},
    }
    lower = {
        "control": {
            "calculation": 2,
            "structure": "ares.cell",
            "startingpot": 2,
            "statistics": {"timing": 2},
        },
        "species": [{"label": "Si", "pseudo": "Si.UPF"}],
        "system": {
            "input_dft": 1,
            "xc_backend": 0,
            "occupations": 1,
            "smearing": 0,
            "vdw_corr": 2,
            "noncolin": 0,
        },
        "kpoints": {"mode": 1, "grid": [4, 4, 4], "shift": [0, 0, 0]},
        "output": {"rho_formats": [0, 2], "save_eigen": 1},
    }
    expected = {
        "control": {
            "calculation": "bands",
            "structure": "ares.cell",
            "startingpot": "file",
            "statistics": {"timing": "summary"},
        },
        "species": [{"label": "Si", "pseudo": "Si.UPF"}],
        "system": {
            "input_dft": "pbe",
            "xc_backend": "builtin",
            "occupations": "smearing",
            "smearing": "gaussian",
            "vdw_corr": "grimme-d3",
            "noncolin": False,
        },
        "kpoints": {"mode": "automatic", "grid": [4, 4, 4], "shift": [0, 0, 0]},
        "output": {
            "rho_formats": ["xsf", "aresbin"],
            "save_eigen": True,
        },
    }
    original = copy.deepcopy(upper)
    assert vocabulary.normalize_document(upper) == expected
    assert upper == original
    assert vocabulary.normalize_document(lower) == expected
    assert vocabulary.emit_document(expected) == {
        "CTRL": {
            "CALC": 2,
            "STRUCT": "ares.cell",
            "POTSRC": 2,
            "STATS": {"TIMING": 2},
        },
        "SPEC": [{"LABEL": "Si", "PSEUDO": "Si.UPF"}],
        "SYS": {
            "DFT": 1,
            "XCBACK": 0,
            "OCC": 1,
            "SMEAR": 0,
            "VDW": 2,
            "NONCOLIN": False,
        },
        "KPTS": {"KMODE": 1, "KGRID": [4, 4, 4], "KSHIFT": [0, 0, 0]},
        "OUT": {"RHOFMT": [0, 2], "SAVEEIG": True},
    }


def test_normalize_accepts_enum_words_and_emit_uses_numeric_codes():
    document = {
        "CTRL": {"CALC": "relax"},
        "KPTS": {"KMODE": "gamma"},
        "OUT": {"RHOFMT": ["xsf", "aresbin"], "SAVEEIG": True},
    }

    normalized = vocabulary.normalize_document(document)

    assert normalized == {
        "control": {"calculation": "relax"},
        "kpoints": {"mode": "gamma"},
        "output": {"rho_formats": ["xsf", "aresbin"], "save_eigen": True},
    }
    assert vocabulary.emit_document(normalized) == {
        "CTRL": {"CALC": 5},
        "KPTS": {"KMODE": 0},
        "OUT": {"RHOFMT": [0, 2], "SAVEEIG": True},
    }


@pytest.mark.parametrize(
    "document",
    [
        {"CTRL": {"CALC": 0, "calculation": 1}},
        {"CTRL": {}, "control": {}},
        {"SYS": {"VDW": 2, "vdw_corr": 2}},
    ],
)
def test_conflicting_spellings_are_rejected(document):
    with pytest.raises(InputError, match="conflicting keys"):
        vocabulary.normalize_document(document)


def test_wrong_case_wrong_scope_and_historical_spellings_are_rejected():
    with pytest.raises(InputError, match="unsupported spelling") as error:
        vocabulary.normalize_document({"KPTS": {"Kmode": 1}})
    assert "KMODE" in (error.value.hint or "")

    with pytest.raises(InputError, match="not valid") as error:
        vocabulary.normalize_document({"SYS": {"KMODE": 1}})
    assert "kpoints" in (error.value.hint or "")

    with pytest.raises(InputError, match="not valid") as error:
        vocabulary.normalize_document({"STATS": {}})
    assert "control" in (error.value.hint or "")

    with pytest.raises(InputError, match="historical spelling") as error:
        vocabulary.normalize_document({"SYS": {"SMEARW": 0.1}})
    assert "DEGAUSS" in (error.value.hint or "")

    with pytest.raises(InputError, match="historical spelling"):
        vocabulary.normalize_document({"KPTS": {"KPATH": []}})

    with pytest.raises(InputError, match="historical spelling"):
        vocabulary.normalize_document({"SYS": {"B_field": [0.0, 0.0, 1.0]}})

    assert vocabulary.canonical_name("system.dipole", "WIDTH") == "width"


@pytest.mark.parametrize(
    ("document", "fragment"),
    [
        ({"CTRL": {"CALC": 99}}, "0=scf"),
        ({"CTRL": {"CALC": "unknown"}}, "unknown enum value"),
        ({"CTRL": {"CALC": [0]}}, "enum word or numeric code"),
        ({"OUT": {"RHOFMT": [0, 99]}}, "2=aresbin"),
        ({"OUT": {"RHOFMT": 0}}, "array"),
    ],
)
def test_enum_validation_errors(document, fragment):
    with pytest.raises(InputError) as error:
        vocabulary.normalize_document(document)
    assert fragment in str(error.value)


def test_boolean_values_accept_toml_booleans_and_integers():
    assert vocabulary.normalize_document({"SYS": {"NONCOLIN": 1}})["system"]["noncolin"] is True
    assert vocabulary.normalize_document({"SYS": {"NONCOLIN": 0}})["system"]["noncolin"] is False
    assert vocabulary.normalize_document({"SYS": {"NONCOLIN": True}})["system"]["noncolin"] is True

    with pytest.raises(InputError, match="boolean"):
        vocabulary.normalize_document({"SYS": {"NONCOLIN": 2}})
    with pytest.raises(InputError, match="boolean"):
        vocabulary.normalize_document({"SYS": {"NONCOLIN": "true"}})

    assert vocabulary.emit_document({"system": {"noncolin": True}})["SYS"] == {"NONCOLIN": True}


def test_input_dft_names_expose_all_supported_names():
    assert vocabulary.INPUT_DFT_NAMES == (
        "pbe",
        "pbe0",
        "hse06",
        "b3lyp",
        "lda",
        "scan",
        "r2scan",
    )
    assert set(vocabulary.INPUT_DFT_HYBRID) <= set(vocabulary.INPUT_DFT_NAMES)


@pytest.mark.parametrize(
    ("system_input", "name", "emitted"),
    [
        ({"DFT": 1}, "pbe", 1),
        ({"DFT": 2}, "pbe0", 2),
        ({"XCBACK": 1, "DFT": 402}, "b3lyp", 402),
        ({"XCBACK": 1, "DFT": 406}, "pbe0", 406),
        ({"XCBACK": 1, "DFT": 428}, "hse06", 428),
        ({"XCBACK": 1, "DFT": [101, 130]}, "pbe", [101, 130]),
        ({"XCBACK": 1, "DFT": [263, 267]}, "scan", [263, 267]),
        ({"XCBACK": 1, "DFT": [497, 498]}, "r2scan", [497, 498]),
        ({"DFT": "hse"}, "hse06", "hse06"),
        ({"DFT": "pz"}, "lda", "lda"),
        ({"XCBACK": 1, "DFT": "pbe"}, "pbe", [101, 130]),
    ],
)
def test_input_dft_spaces_and_emit(system_input, name, emitted):
    normalized = vocabulary.normalize_document({"SYS": system_input})
    assert normalized["system"]["input_dft"] == name
    output = vocabulary.emit_document(normalized)
    assert output["SYS"]["DFT"] == emitted
    if "XCBACK" in system_input:
        assert output["SYS"]["XCBACK"] == system_input["XCBACK"]


@pytest.mark.parametrize(
    "system_input",
    [
        {"XCBACK": 0, "DFT": 428},
        {"XCBACK": 1, "DFT": 1},
        {"XCBACK": 0, "DFT": [101, 130]},
        {"XCBACK": 1, "DFT": 42},
        {"DFT": 3},
        {"DFT": "unknown"},
        {"XCBACK": 1, "DFT": "unknown"},
    ],
)
def test_input_dft_errors(system_input):
    with pytest.raises(InputError):
        vocabulary.normalize_document({"SYS": system_input})


def test_xc_backend_aliases_and_conflicts():
    normalized = vocabulary.normalize_document({"SYS": {"LIBXC": 1, "DFT": 428}})
    assert normalized["system"] == {
        "xc_backend": "libxc",
        "input_dft": "hse06",
    }
    output = vocabulary.emit_document(normalized)
    assert output["SYS"] == {"XCBACK": 1, "DFT": 428}
    assert "LIBXC" not in output["SYS"]

    same = vocabulary.normalize_document({"SYS": {"XCBACK": 1, "LIBXC": True, "DFT": 428}})
    assert same["system"]["xc_backend"] == "libxc"
    assert "libxc" not in same["system"]
    assert vocabulary.emit_document(same)["SYS"] == {"XCBACK": 1, "DFT": 428}

    with pytest.raises(InputError, match="conflicts"):
        vocabulary.normalize_document({"SYS": {"XCBACK": 1, "LIBXC": 0}})

    with pytest.raises(InputError, match="conflicting keys"):
        vocabulary.normalize_document({"SYS": {"XCBACK": 1, "xc_backend": 0}})

    only_libxc = vocabulary.normalize_document({"SYS": {"LIBXC": False}})
    assert only_libxc["system"] == {"xc_backend": "builtin"}
    assert vocabulary.emit_document(only_libxc)["SYS"] == {"XCBACK": 0}


@pytest.mark.parametrize(
    ("value", "key", "internal", "emitted_key", "emitted"),
    [
        (0, "vdw_corr", "none", "VDW", 0),
        (2, "vdw_corr", "grimme-d3", "VDW", 2),
        (3, "vdw_correction", 3, "VDWCORR", 3),
        (9, "vdw_correction", 9, "VDWCORR", 9),
        ("D3Z", "vdw_correction", "D3Z", "VDWCORR", "D3Z"),
        ("d3z", "vdw_correction", "d3z", "VDWCORR", "d3z"),
    ],
)
def test_vdw_value_dependent_name(value, key, internal, emitted_key, emitted):
    normalized = vocabulary.normalize_document({"SYS": {"VDW": value}})
    assert normalized["system"] == {key: internal}
    assert vocabulary.emit_document(normalized)["SYS"] == {emitted_key: emitted}


def test_vdwcorr_keeps_special_recipe_values():
    normalized = vocabulary.normalize_document({"SYS": {"VDWCORR": 3}})
    assert normalized["system"] == {"vdw_correction": 3}
    assert vocabulary.emit_document(normalized)["SYS"] == {"VDWCORR": 3}


def test_arrays_of_tables_and_unknown_fields():
    normalized = vocabulary.normalize_document(
        {
            "SYS": {
                "MAGNET": [
                    {"ATOMS": [1], "VALUE": 0.1},
                ]
            }
        }
    )
    assert normalized == {"system": {"magnetization": [{"atoms": [1], "value": 0.1}]}}
    assert vocabulary.emit_document(normalized) == {
        "SYS": {"MAGNET": [{"ATOMS": [1], "VALUE": 0.1}]}
    }

    with_unknown = vocabulary.normalize_document(
        {"CTRL": {"FUTURE_OPTION": 1, "STATS": {"FUTURE_STAT": 2}}}
    )
    assert with_unknown == {
        "control": {
            "FUTURE_OPTION": 1,
            "statistics": {"FUTURE_STAT": 2},
        }
    }
    assert vocabulary.unknown_fields(with_unknown) == [
        "control.FUTURE_OPTION",
        "control.statistics.FUTURE_STAT",
    ]
    assert vocabulary.emit_document(with_unknown) == {
        "CTRL": {"FUTURE_OPTION": 1, "STATS": {"FUTURE_STAT": 2}}
    }


def test_unknown_fields_accepts_raw_and_normalized_documents():
    raw = {"CTRL": {"FUTURE_OPTION": 1}}
    assert vocabulary.unknown_fields(raw) == ["CTRL.FUTURE_OPTION"]
    assert vocabulary.unknown_fields(vocabulary.normalize_document(raw)) == [
        "control.FUTURE_OPTION"
    ]


def test_public_name_and_enum_helpers_validate_inputs():
    with pytest.raises(InputError, match="unknown ARES input name"):
        vocabulary.canonical_name("system", "NOT_A_FIELD")
    with pytest.raises(InputError, match="unknown canonical name"):
        vocabulary.uppercase_name("system", "not_a_field")
    with pytest.raises(InputError, match="unknown vocabulary scope"):
        vocabulary.canonical_name("nope", "CALC")
    with pytest.raises(InputError, match="unknown code"):
        vocabulary.enum_word("control.calculation", 99)
    with pytest.raises(InputError, match="unknown enum word"):
        vocabulary.enum_code("control.calculation", "nope")
    with pytest.raises(InputError, match="unknown enum key"):
        vocabulary.enum_word("control.nope", 0)


def test_vocabulary_import_does_not_load_heavy_dependencies():
    code = (
        "import sys\n"
        "import ares_tools.ares.vocabulary\n"
        "loaded = {'ase', 'matplotlib', 'scipy'} & set(sys.modules)\n"
        "assert not loaded, sorted(loaded)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
