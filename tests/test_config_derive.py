"""Configuration derivation tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import toml

from ares_tools.ares import config
from ares_tools.core.errors import FileIOError, InputError, UsageError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
BANDS_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "bands_si_gamma" / "ares.toml"

CALC_CODES = {
    "scf": 0,
    "relax": 5,
    "vc-relax": 6,
    "md": 7,
    "nscf": 1,
    "bands": 2,
    "dos": 3,
    "pdos": 4,
    "optics": 11,
    "pao": 10,
}
FIXED_TASKS = {"nscf", "bands", "dos", "pdos", "optics", "pao"}
EXPECTED_OUTPUTS = {
    "scf": {"SAVEWFC": True, "SAVERHO": True, "SAVEEIG": True},
    "relax": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": True,
        "TRAJ": True,
    },
    "vc-relax": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": True,
        "TRAJ": True,
    },
    "md": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": False,
        "TRAJ": False,
    },
    "nscf": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": True,
        "SAVEBANDS": False,
        "SAVEDOS": False,
        "SAVEOPTICS": False,
        "TRAJ": False,
    },
    "bands": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": True,
        "SAVEBANDS": True,
        "SAVEDOS": False,
        "SAVEOPTICS": False,
        "TRAJ": False,
    },
    "dos": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": True,
        "SAVEBANDS": False,
        "SAVEDOS": True,
        "SAVEOPTICS": False,
        "TRAJ": False,
    },
    "pdos": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEEIG": True,
        "SAVEBANDS": False,
        "SAVEDOS": True,
        "SAVEOPTICS": False,
        "TRAJ": False,
    },
    "optics": {
        "SAVEWFC": False,
        "SAVERHO": False,
        "SAVEBANDS": False,
        "SAVEDOS": False,
        "SAVEOPTICS": True,
        "TRAJ": False,
    },
    "pao": None,
}


def _copy_scf(tmp_path: Path, name: str = "source.toml", *, calculation: int | None = None):
    text = SCF_INPUT.read_text(encoding="utf-8")
    if calculation is not None:
        text = text.replace("[control]", f"[control]\ncalculation = {calculation}", 1)
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _kpoints_line(tmp_path: Path, name: str = "kpoints.toml") -> Path:
    path = tmp_path / name
    path.write_text(
        '[KPTS]\nKMODE = 4\nNKPTS = 4\nKWKPATH = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n',
        encoding="utf-8",
    )
    return path


def _kpoints_automatic(tmp_path: Path, name: str = "automatic.toml") -> Path:
    path = tmp_path / name
    path.write_text("[KPTS]\nKMODE = 1\nKGRID = [2, 2, 2]\n", encoding="utf-8")
    return path


def _kpoints_explicit(tmp_path: Path, name: str = "explicit.toml") -> Path:
    path = tmp_path / name
    path.write_text(
        "[KPTS]\nKMODE = 3\nKPOINTS = [[0.0, 0.0, 0.0, 1.0]]\n",
        encoding="utf-8",
    )
    return path


def _optics_fragment(tmp_path: Path, name: str = "optics.toml") -> Path:
    path = tmp_path / name
    path.write_text(
        "[OPT]\nOMEGAMAX = 10.0\nNEDOS = 100\nCSHIFT = 0.1\n",
        encoding="utf-8",
    )
    return path


def _build(tmp_path: Path, *, source: Path = SCF_INPUT, task: str = "bands", **overrides):
    options = {
        "source_path": source,
        "task": task,
        "output_path": tmp_path / "derived.toml",
    }
    if task in {"bands", "nscf"} and "kpoints_path" not in overrides:
        options["kpoints_path"] = _kpoints_line(tmp_path)
    options.update(overrides)
    return config.build_derived_config(**options)


def _write_cell(path: Path, *, labels: str, counts: str) -> Path:
    if counts == "1 1":
        positions = ("0 0 0", "0.5 0.5 0.5")
    else:
        positions = ("0 0 0", "0.5 0.5 0.5")
    path.write_text(
        "\n".join(
            [
                "title",
                "1.0",
                "5 0 0",
                "0 5 0",
                "0 0 5",
                labels,
                counts,
                "Direct",
                *positions,
            ]
        ),
        encoding="utf-8",
    )
    return path


def _structured_source(tmp_path: Path, name: str = "source.toml") -> Path:
    _write_cell(tmp_path / "structure.cell", labels="Si O", counts="1 1")
    path = tmp_path / name
    path.write_text(
        "\n".join(
            [
                "[CTRL]",
                "CALC = 0",
                'STRUCT = "structure.cell"',
                'PPDIR = "pot"',
                'PREFIX = "Si1O1"',
                'OUTDIR = "out"',
                "",
                "[[SPEC]]",
                'LABEL = "Si"',
                'PSEUDO = "Si.UPF"',
                "MAG = 0.2",
                "ANGLE1 = 10.0",
                "ANGLE2 = 20.0",
                "",
                "[[SPEC]]",
                'LABEL = "O"',
                'PSEUDO = "O.UPF"',
                "",
                "[SYS]",
                "ECUT = 10.0",
                "ERHO = 40.0",
                "VDWCORR = 0",
                "",
                "[KPTS]",
                "KMODE = 0",
            ]
        ),
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize("task", list(CALC_CODES))
def test_derive_all_target_tasks_from_scf(tmp_path, task):
    document, notices = _build(tmp_path, task=task)

    assert document["CTRL"]["CALC"] == CALC_CODES[task]
    expected_output = EXPECTED_OUTPUTS[task]
    if expected_output is None:
        assert "OUT" not in document
    else:
        assert document["OUT"] == expected_output
    if task in FIXED_TASKS:
        assert document["CTRL"]["POTSRC"] == 2
        assert any("empty-band" in notice for notice in notices)
        assert "FORCES" not in document["CTRL"]
        assert "STRESS" not in document["CTRL"]
    else:
        assert "POTSRC" not in document["CTRL"]

    if task in {"scf", "relax", "vc-relax"}:
        assert document["CTRL"]["FORCES"] is True
        assert document["CTRL"]["STRESS"] is True
    if task in {"relax", "vc-relax"}:
        assert document["ION"]["IONDYN"] == 1
    else:
        assert "ION" not in document
    if task == "vc-relax":
        assert document["LATT"]["CELLDYN"] == 4
    else:
        assert "LATT" not in document
    if task == "optics":
        assert document["OPT"] == {
            "OMEGAMAX": 1.102479665270,
            "NEDOS": 600,
            "CSHIFT": 0.004997907816,
        }
    else:
        assert "OPT" not in document

    if task == "md":
        assert any("md" in notice for notice in notices)
    if task in {"bands", "nscf"}:
        assert document["KPTS"]["KMODE"] == 4


def test_self_contained_target_accepts_non_scf_source(tmp_path):
    source = _copy_scf(tmp_path, calculation=5)

    document, _notices = _build(tmp_path, source=source, task="scf")

    assert document["CTRL"]["CALC"] == 0


def test_derived_input_fills_missing_basic_settings(tmp_path):
    source = tmp_path / "minimal.toml"
    source.write_text(
        "[CTRL]\n"
        "CALC = 0\n"
        'STRUCT = "si.cell"\n'
        'PPDIR = "."\n'
        "[[SPEC]]\n"
        'LABEL = "Si"\n'
        'PSEUDO = "Si.upf"\n'
        "[KPTS]\n"
        "KMODE = 0\n",
        encoding="utf-8",
    )

    document, _notices = _build(tmp_path, source=source, task="optics")

    assert document["SYS"] == {
        "ECUT": 0.0,
        "ERHO": 0.0,
        "NBND": 0,
        "OCC": 0,
        "SMEAR": 0,
        "DEGAUSS": 0.0,
    }
    assert document["ELEC"] == {
        "MAXSCF": 100,
        "CONV": 1.0e-6,
        "BETA": 0.7,
    }
    assert document["SYMMET"] == {"SYMM": True}
    assert document["OUT"] == EXPECTED_OUTPUTS["optics"]
    assert document["OPT"] == {
        "OMEGAMAX": config.OPTICS_OMEGA_MAX_DEFAULT,
        "NEDOS": config.OPTICS_NPOINTS_DEFAULT,
        "CSHIFT": config.OPTICS_BROADENING_DEFAULT,
    }
    assert "FORCES" not in document["CTRL"]
    assert "STRESS" not in document["CTRL"]


def test_derived_hybrid_input_defaults_symmetry_off(tmp_path):
    source = tmp_path / "hybrid.toml"
    source.write_text(
        "[CTRL]\n"
        "CALC = 0\n"
        'STRUCT = "si.cell"\n'
        'PPDIR = "."\n'
        "[[SPEC]]\n"
        'LABEL = "Si"\n'
        'PSEUDO = "Si.upf"\n'
        "[SYS]\n"
        'DFT = "pbe0"\n'
        "[KPTS]\n"
        "KMODE = 0\n",
        encoding="utf-8",
    )

    document, _notices = _build(tmp_path, source=source, task="optics")

    assert document["SYMMET"] == {"SYMM": False}


@pytest.mark.parametrize("task", ["nscf", "bands", "dos", "pdos", "optics"])
def test_fixed_potential_target_rejects_non_scf_source(tmp_path, task):
    source = _copy_scf(tmp_path, calculation=2)

    with pytest.raises(InputError, match="requires an SCF source"):
        _build(tmp_path, source=source, task=task)


def test_source_output_is_not_inherited_and_warns(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8") + "\n[output]\nsave_eigen = true\nsave_wfc = true\n",
        encoding="utf-8",
    )

    document, notices = _build(tmp_path, source=source, task="optics")

    assert document["OUT"] == EXPECTED_OUTPUTS["optics"]
    assert any("not inherited" in notice for notice in notices)
    assert "SAVEEIG" not in toml.dumps(document)


def test_unknown_fields_are_preserved_and_warned(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8") + "\n[future]\nvalue = 1\n",
        encoding="utf-8",
    )

    document, notices = _build(tmp_path, source=source, task="scf")

    assert document["future"] == {"value": 1}
    assert any("unknown field" in notice and "'future'" in notice for notice in notices)


def test_paths_are_rebased_to_output_directory(tmp_path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    _write_cell(source_dir / "structure.cell", labels="Si O", counts="1 1")
    (source_dir / "v.pairs").write_text("", encoding="utf-8")
    source = source_dir / "ares.toml"
    source.write_text(
        "\n".join(
            [
                "[CTRL]",
                "CALC = 0",
                'STRUCT = "structure.cell"',
                'PPDIR = "pot"',
                'PREFIX = "Si1O1"',
                'OUTDIR = "out"',
                "[[SPEC]]",
                'LABEL = "Si"',
                'PSEUDO = "Si.UPF"',
                "[SYS]",
                "VDWCORR = 0",
                "[ADV.DFTU]",
                "DFTUON = true",
                'VPAIRS = "v.pairs"',
                "[[ADV.DFTU.UHUBB]]",
                'SPECTYPE = "Si"',
                'ORBITAL = "3d"',
                "U = 0.1",
                "J = 0.0",
                "[KPTS]",
                "KMODE = 0",
            ]
        ),
        encoding="utf-8",
    )
    output = tmp_path / "out" / "derived.toml"
    output.parent.mkdir()

    document, _notices = _build(tmp_path, source=source, task="scf", output_path=output)

    assert document["CTRL"]["STRUCT"] == "../source/structure.cell"
    assert document["CTRL"]["PPDIR"] == "../source/pot"
    assert document["ADV"]["DFTU"]["VPAIRS"] == "../source/v.pairs"
    assert document["CTRL"]["OUTDIR"] == "out"


def test_read_and_pao_paths_are_rebased_to_output_directory(tmp_path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    _write_cell(source_dir / "structure.cell", labels="Si O", counts="1 1")
    (source_dir / "restart").mkdir()
    (source_dir / "density.xsf").write_text("", encoding="utf-8")
    (source_dir / "old.wfc").mkdir()
    (source_dir / "old.wfc" / "manifest.json").write_text("{}", encoding="utf-8")
    (source_dir / "pao_tables").mkdir()
    (source_dir / "bands_path.dat").write_text("", encoding="utf-8")
    source = source_dir / "ares.toml"
    source.write_text(
        "\n".join(
            [
                "[CTRL]",
                "CALC = 0",
                'STRUCT = "structure.cell"',
                'PPDIR = "."',
                'READRESTART = "restart"',
                'READRHO = "density.xsf"',
                'READWFC = "old.wfc/manifest.json"',
                "[PAO]",
                'PAOBSP = "pao_tables"',
                'PAOPBD = "bands_path.dat"',
            ]
        ),
        encoding="utf-8",
    )
    output = tmp_path / "out" / "derived.toml"
    output.parent.mkdir()

    document, _notices = _build(tmp_path, source=source, task="scf", output_path=output)

    assert document["CTRL"]["READRESTART"] == "../source/restart"
    assert document["CTRL"]["READRHO"] == "../source/density.xsf"
    assert document["CTRL"]["READWFC"] == "../source/old.wfc/manifest.json"
    assert document["PAO"]["PAOBSP"] == "../source/pao_tables"
    assert document["PAO"]["PAOPBD"] == "../source/bands_path.dat"


def test_fixed_target_rejects_source_state_overrides(tmp_path):
    overrides = [
        {"structure_path": tmp_path / "new.cell"},
        {"species": ["Si:Si2.UPF"]},
        {"pseudo_dir": tmp_path / "pot"},
        {"input_dft": "pbe"},
        {"xc_backend": "libxc"},
        {"nspin": 2},
        {"ecut": 20},
        {"erho": 80},
        {"fft_grid": (24, 24, 24)},
    ]
    for override in overrides:
        with pytest.raises(InputError, match="does not allow source-state overrides"):
            _build(tmp_path, task="bands", **override)


def test_structure_override_revalidates_source_species(tmp_path):
    source = _structured_source(tmp_path)
    matching = _write_cell(tmp_path / "matching.cell", labels="Si O", counts="1 1")

    document, _notices = _build(
        tmp_path,
        source=source,
        task="scf",
        structure_path=matching,
    )
    assert document["CTRL"]["STRUCT"] == "matching.cell"
    assert [entry["LABEL"] for entry in document["SPEC"]] == ["Si", "O"]

    mismatching = _write_cell(tmp_path / "mismatch.cell", labels="H He", counts="1 1")
    with pytest.raises(InputError, match="does not match the target structure"):
        _build(tmp_path, source=source, task="scf", structure_path=mismatching)


def test_species_override_preserves_per_species_fields(tmp_path):
    source = _structured_source(tmp_path)

    document, _notices = _build(
        tmp_path,
        source=source,
        task="scf",
        species=["Si:Si2.UPF", "O:O2.UPF"],
    )

    assert [entry["PSEUDO"] for entry in document["SPEC"]] == ["Si2.UPF", "O2.UPF"]
    assert document["SPEC"][0]["MAG"] == 0.2
    assert document["SPEC"][0]["ANGLE1"] == 10.0
    assert document["SPEC"][0]["ANGLE2"] == 20.0


def test_structure_override_with_new_species_mapping(tmp_path):
    source = _structured_source(tmp_path)
    new_cell = _write_cell(tmp_path / "new.cell", labels="H He", counts="1 1")

    document, _notices = _build(
        tmp_path,
        source=source,
        task="scf",
        structure_path=new_cell,
        species=["H:H.UPF", "He:He.UPF"],
    )

    assert [entry["LABEL"] for entry in document["SPEC"]] == ["H", "He"]
    assert [entry["PSEUDO"] for entry in document["SPEC"]] == ["H.UPF", "He.UPF"]


def test_self_contained_numeric_overrides(tmp_path):
    document, _notices = _build(
        tmp_path,
        task="scf",
        nspin=2,
        ecut=20,
        erho=80,
        fft_grid=(24, 24, 24),
        nbnd=12,
    )

    assert document["SYS"]["NSPIN"] == 2
    assert document["SYS"]["ECUT"] == 20.0
    assert document["SYS"]["ERHO"] == 80.0
    assert document["SYS"]["NR1"] == 24
    assert document["SYS"]["NBND"] == 12


def test_self_contained_pseudo_dir_and_kpoints_overrides(tmp_path):
    source = _structured_source(tmp_path)
    kpoints = _kpoints_automatic(tmp_path)

    document, _notices = _build(
        tmp_path,
        source=source,
        task="scf",
        pseudo_dir=tmp_path / "new-pot",
        kpoints_path=kpoints,
    )

    assert document["CTRL"]["PPDIR"] == "new-pot"
    assert document["KPTS"] == {"KMODE": 1, "KGRID": [2, 2, 2]}


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"nspin": 3}, "unsupported NSPIN"),
        ({"ecut": -1}, "non-negative"),
        ({"erho": float("inf")}, "finite"),
        ({"fft_grid": (24, 0, 24)}, "three positive integers"),
        ({"nbnd": 0}, "positive integer"),
    ],
)
def test_self_contained_numeric_validation(tmp_path, overrides, message):
    with pytest.raises(InputError, match=message):
        _build(tmp_path, task="scf", **overrides)


def test_xc_override_preserves_other_selector(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8").replace(
            'input_dft = "lda"',
            'input_dft = "lda"\nxc_backend = 1',
        ),
        encoding="utf-8",
    )

    document, _notices = _build(
        tmp_path,
        source=source,
        task="scf",
        input_dft="pbe0",
    )

    assert document["SYS"]["DFT"] == 406
    assert document["SYS"]["XCBACK"] == 1


def test_xc_backend_override_preserves_input_dft(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8").replace('input_dft = "lda"', 'input_dft = "pbe0"'),
        encoding="utf-8",
    )

    document, _notices = _build(tmp_path, source=source, task="scf", xc_backend="libxc")

    assert document["SYS"]["DFT"] == 406
    assert document["SYS"]["XCBACK"] == 1


def test_xc_override_rejects_inconsistent_scan(tmp_path):
    with pytest.raises(InputError, match="requires --xc-backend libxc"):
        _build(tmp_path, task="scf", input_dft="scan")


def test_kpoints_required_but_mode_only_checked_for_bands(tmp_path):
    with pytest.raises(InputError, match="requires --kpoints"):
        config.build_derived_config(
            source_path=SCF_INPUT,
            task="bands",
            output_path=tmp_path / "bands.toml",
        )
    with pytest.raises(InputError, match="requires --kpoints"):
        config.build_derived_config(
            source_path=SCF_INPUT,
            task="nscf",
            output_path=tmp_path / "nscf.toml",
        )

    auto = _kpoints_automatic(tmp_path)
    with pytest.raises(InputError, match="line or explicit"):
        _build(tmp_path, task="bands", kpoints_path=auto)

    document, _notices = _build(tmp_path, task="nscf", kpoints_path=auto)
    assert document["KPTS"]["KMODE"] == 1

    explicit = _kpoints_explicit(tmp_path)
    document, _notices = _build(tmp_path, task="nscf", kpoints_path=explicit)
    assert document["KPTS"]["KMODE"] == 3


def test_dos_line_kpoints_warns_not_rejects(tmp_path):
    line = _kpoints_line(tmp_path)

    document, notices = _build(tmp_path, task="dos", kpoints_path=line)

    assert document["KPTS"]["KMODE"] == 4
    assert any("line k-point mode is only accepted" in notice for notice in notices)


def test_dos_reuses_source_kpoints_or_uses_fragment(tmp_path):
    reused, _notices = _build(tmp_path, task="dos")
    assert reused["KPTS"] == {"KMODE": 0}

    auto = _kpoints_automatic(tmp_path)
    overridden, _notices = _build(tmp_path, task="dos", kpoints_path=auto)
    assert overridden["KPTS"] == {"KMODE": 1, "KGRID": [2, 2, 2]}


def test_optics_fragment_replaces_source_optics(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8") + "\n[OPT]\nOMEGAMAX = 5.0\nNEDOS = 50\n",
        encoding="utf-8",
    )
    fragment = _optics_fragment(tmp_path)

    document, _notices = _build(
        tmp_path,
        source=source,
        task="optics",
        optics_path=fragment,
    )

    assert document["OPT"] == {"OMEGAMAX": 10.0, "NEDOS": 100, "CSHIFT": 0.1}
    assert document["OUT"] == EXPECTED_OUTPUTS["optics"]


def test_optics_file_is_rejected_for_other_tasks(tmp_path):
    fragment = _optics_fragment(tmp_path)

    with pytest.raises(InputError, match="only valid with --task optics"):
        _build(tmp_path, task="bands", optics_path=fragment)


def test_nbnd_is_not_increased_automatically(tmp_path):
    document, notices = _build(tmp_path, task="bands")
    assert document["SYS"]["NBND"] == 8
    assert any("empty-band" in notice for notice in notices)

    explicit, explicit_notices = _build(tmp_path, task="bands", nbnd=12)
    assert explicit["SYS"]["NBND"] == 12
    assert not any("empty-band" in notice for notice in explicit_notices)


def test_written_output_has_task_out_section_and_roundtrips(tmp_path):
    output = tmp_path / "bands.toml"
    path, _notices = config.derive_config(
        source_path=SCF_INPUT,
        task="bands",
        output_path=output,
        kpoints_path=_kpoints_line(tmp_path),
    )

    text = path.read_text(encoding="utf-8")
    assert "[OUT]" in text
    assert "SAVEBANDS = true" in text
    assert "SAVEEIG = true" in text
    assert "FORCES" not in text
    assert "STRESS" not in text
    parsed = config.load(path)
    assert parsed["control"]["calculation"] == "bands"
    assert parsed["control"]["startingpot"] == "file"


def test_derived_output_can_omit_comments(tmp_path):
    output = tmp_path / "bands.toml"
    path, _notices = config.derive_config(
        source_path=SCF_INPUT,
        task="bands",
        output_path=output,
        kpoints_path=_kpoints_line(tmp_path),
        comments=False,
    )

    text = path.read_text(encoding="utf-8")
    assert "CALC = 2" in text
    assert "# task code:" not in text


def test_default_input_and_output_paths(tmp_path, monkeypatch):
    (tmp_path / "scf.toml").write_text(SCF_INPUT.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    path, _notices = config.derive_config(task="relax")

    assert path == (tmp_path / "relax.toml").resolve()
    assert path.is_file()


def test_default_input_falls_back_to_ares_toml(tmp_path, monkeypatch):
    (tmp_path / "ares.toml").write_text(SCF_INPUT.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    path, _notices = config.derive_config(task="relax")

    assert path == (tmp_path / "relax.toml").resolve()
    assert path.is_file()


def test_missing_default_input_is_an_io_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with pytest.raises(FileIOError, match="no source configuration found"):
        config.derive_config(task="relax")


def test_output_safety_and_force(tmp_path):
    output = tmp_path / "scf.toml"
    config.derive_config(
        source_path=SCF_INPUT,
        task="scf",
        output_path=output,
    )
    with pytest.raises(FileIOError, match="already exists"):
        config.derive_config(source_path=SCF_INPUT, task="scf", output_path=output)
    config.derive_config(
        source_path=SCF_INPUT,
        task="scf",
        output_path=output,
        force=True,
    )

    with pytest.raises(FileIOError, match="source configuration"):
        config.derive_config(source_path=SCF_INPUT, task="scf", output_path=SCF_INPUT)
    with pytest.raises(UsageError):
        config.derive_config(source_path=SCF_INPUT, task="scf", output_path="-")


def test_output_cannot_overwrite_fragment_or_structure(tmp_path):
    kpoints = _kpoints_line(tmp_path)
    with pytest.raises(FileIOError, match="input file"):
        config.derive_config(
            source_path=SCF_INPUT,
            task="bands",
            output_path=kpoints,
            kpoints_path=kpoints,
            force=True,
        )

    source = _structured_source(tmp_path)
    structure = tmp_path / "structure.cell"
    with pytest.raises(FileIOError, match="input file"):
        config.derive_config(
            source_path=source,
            task="scf",
            output_path=structure,
            force=True,
        )


def test_source_structure_and_vpairs_are_protected(tmp_path):
    source = _structured_source(tmp_path)
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("", encoding="utf-8")
    source.write_text(
        source.read_text(encoding="utf-8") + '\n[ADV.DFTU]\nVPAIRS = "v.pairs"\n',
        encoding="utf-8",
    )
    with pytest.raises(FileIOError, match="input file"):
        config.derive_config(
            source_path=source,
            task="scf",
            output_path=v_pairs,
        )


def test_source_structure_is_protected_after_override(tmp_path):
    source = _structured_source(tmp_path)
    replacement = _write_cell(tmp_path / "replacement.cell", labels="Si O", counts="1 1")
    source_structure = tmp_path / "structure.cell"

    with pytest.raises(FileIOError, match="input file"):
        config.derive_config(
            source_path=source,
            task="scf",
            output_path=source_structure,
            structure_path=replacement,
        )


def test_source_configuration_is_not_modified(tmp_path):
    source = _structured_source(tmp_path)
    before = source.read_bytes()

    config.derive_config(
        source_path=source,
        task="scf",
        output_path=tmp_path / "derived.toml",
    )

    assert source.read_bytes() == before


def test_derive_vc_relax_cell_dofree(tmp_path):
    document, _notices = _build(tmp_path, task="vc-relax", cell_dofree="2dxy")

    assert document["LATT"]["CELLDOF"] == 10
    with pytest.raises(InputError, match="only valid with --task vc-relax"):
        _build(tmp_path, task="scf", cell_dofree="2dxy")


def test_optics_direct_parameters_merge_and_validation(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8") + "\n[OPT]\nOMEGAMAX = 5.0\nNEDOS = 50\n",
        encoding="utf-8",
    )
    fragment = _optics_fragment(tmp_path)

    document, _notices = _build(tmp_path, source=source, task="optics", optics_omega_max=1.5)
    assert document["OPT"] == {
        "OMEGAMAX": 1.5,
        "NEDOS": 50,
        "CSHIFT": config.OPTICS_BROADENING_DEFAULT,
    }

    document, _notices = _build(
        tmp_path,
        task="optics",
        optics_omega_max=1.5,
        optics_npoints=800,
        optics_broadening=0.01,
    )
    assert document["OPT"] == {"OMEGAMAX": 1.5, "NEDOS": 800, "CSHIFT": 0.01}

    with pytest.raises(InputError, match="cannot be combined"):
        _build(
            tmp_path,
            task="optics",
            optics_path=fragment,
            optics_omega_max=1.5,
        )
    with pytest.raises(InputError, match="direct optics options"):
        _build(tmp_path, task="bands", optics_omega_max=1.5)
    with pytest.raises(InputError, match="positive"):
        _build(tmp_path, task="optics", optics_omega_max=0.0)
    with pytest.raises(InputError, match=">= 2"):
        _build(tmp_path, task="optics", optics_npoints=1)
    with pytest.raises(InputError, match="positive"):
        _build(tmp_path, task="optics", optics_broadening=0.0)


def test_optics_rejects_legacy_source_fields(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8") + "\n[OPT]\nomega_max_ev = 30.0\n",
        encoding="utf-8",
    )

    with pytest.raises(InputError, match="legacy eV optics"):
        _build(tmp_path, source=source, task="optics")


def test_optics_accepts_current_lowercase_fields(tmp_path):
    source = _copy_scf(tmp_path)
    source.write_text(
        source.read_text(encoding="utf-8")
        + "\n[optics]\nomega_max = 1.5\nnpoints = 800\nbroadening = 0.01\n",
        encoding="utf-8",
    )

    document, _notices = _build(tmp_path, source=source, task="optics")

    assert document["OPT"] == {"OMEGAMAX": 1.5, "NEDOS": 800, "CSHIFT": 0.01}
