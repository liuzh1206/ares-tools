"""Configuration initialization generation tests."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
import toml

from ares_tools.ares import config, vocabulary
from ares_tools.core.errors import FileIOError, InputError, UsageError


def _cell_text(*, labels: str = "Si O", counts: str = "2 2") -> str:
    positions = {
        "2 2": (
            "0 0 0",
            "0.25 0.25 0.25",
            "0.5 0.5 0.5",
            "0.75 0.75 0.75",
        ),
        "0": (),
    }[counts]
    return "\n".join(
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
    )


def _write_cell(path: Path, *, counts: str = "2 2", labels: str = "Si O") -> Path:
    path.write_text(_cell_text(labels=labels, counts=counts), encoding="utf-8")
    return path


def _write_kpoints(path: Path, text: str = "[KPTS]\nKMODE = 0\n") -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def _build(tmp_path: Path, **overrides):
    structure = overrides.pop("structure_path", None)
    if structure is None:
        structure = _write_cell(tmp_path / "si.cell")
    kpoints_path = overrides.pop("kpoints_path", None)
    if kpoints_path is None:
        kpoints_path = _write_kpoints(tmp_path / "kpoints.toml")
    options = {
        "task": "scf",
        "structure_path": structure,
        "kpoints_path": kpoints_path,
        "species": ["Si:Si.UPF", "O:O.UPF"],
        "pseudo_dir": tmp_path / "pot",
        "output_path": tmp_path / "ares.toml",
    }
    options.update(overrides)
    return config.build_init_config(**options)


@pytest.mark.parametrize(
    ("task", "code"),
    [("scf", 0), ("relax", 5), ("vc-relax", 6), ("md", 7)],
)
def test_build_task_codes(tmp_path, task, code):
    document = _build(tmp_path, task=task)

    expected_control = {
        "CALC": code,
        "STRUCT": "si.cell",
        "PPDIR": "pot",
        "PREFIX": "Si2O2",
        "OUTDIR": "out",
    }
    if task in {"scf", "relax", "vc-relax"}:
        expected_control["FORCES"] = True
        expected_control["STRESS"] = True
    assert document["CTRL"] == expected_control
    assert document["SPEC"] == [
        {"LABEL": "Si", "PSEUDO": "Si.UPF"},
        {"LABEL": "O", "PSEUDO": "O.UPF"},
    ]
    assert document["SYS"] == {
        "ECUT": 0.0,
        "ERHO": 0.0,
        "NBND": 0,
        "OCC": 0,
        "SMEAR": 0,
        "DEGAUSS": 0.0,
    }
    assert document["SYMMET"] == {"SYMM": True}
    assert document["ELEC"] == {"CONV": 1.0e-6, "MAXSCF": 100, "BETA": 0.7}
    assert document["KPTS"] == {"KMODE": 0}
    if task in ("relax", "vc-relax"):
        assert document["ION"] == {
            "IONDYN": 1,
            "NSTEP": 50,
            "ETOTTHR": 1.0e-4,
            "FTHR": 1.0e-3,
        }
        assert document["OUT"] == {
            "SAVEWFC": False,
            "SAVERHO": False,
            "SAVEEIG": True,
            "TRAJ": True,
        }
    elif task == "md":
        assert document["OUT"] == {
            "SAVEWFC": False,
            "SAVERHO": False,
            "SAVEEIG": False,
            "TRAJ": False,
        }
    else:
        assert document["OUT"] == {
            "SAVEWFC": True,
            "SAVERHO": True,
            "SAVEEIG": True,
        }
    if task == "vc-relax":
        assert document["LATT"] == {
            "CELLDYN": 4,
            "PRESS": 0.0,
            "CTHR": 0.5,
            "CELLDOF": 0,
        }


def test_build_uses_supplied_kpoints(tmp_path):
    kpoints = _write_kpoints(
        tmp_path / "automatic.toml",
        "[KPTS]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )

    document = _build(tmp_path, kpoints_path=kpoints)

    assert document["KPTS"] == {"KMODE": 1, "KGRID": [2, 2, 2]}


def test_default_prefix_skips_zero_count_and_allows_override(tmp_path):
    document = _build(tmp_path)
    assert document["CTRL"]["PREFIX"] == "Si2O2"

    override = _build(tmp_path, prefix="custom")
    assert override["CTRL"]["PREFIX"] == "custom"
    assert override["CTRL"]["OUTDIR"] == "out"

    outdir = _build(tmp_path, outdir="work")
    assert outdir["CTRL"]["OUTDIR"] == "work"


def test_species_default_to_label_upf_and_pseudo_dir_default_dot(tmp_path, monkeypatch):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)

    document = config.build_init_config(
        task="scf",
        structure_path=structure,
        kpoints_path=_write_kpoints(tmp_path / "kpoints.toml"),
        output_path=tmp_path / "ares.toml",
    )

    assert document["SPEC"] == [
        {"LABEL": "Si", "PSEUDO": "Si.upf"},
        {"LABEL": "O", "PSEUDO": "O.upf"},
    ]
    assert document["CTRL"]["PPDIR"] == "."


def test_resolve_init_structure_defaults_to_current_ares_cell(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert config.resolve_init_structure() == Path("ares.cell")


def test_resolve_init_structure_uses_outdir_final_cell(tmp_path):
    outdir = tmp_path / "out"
    outdir.mkdir()
    final = _write_cell(outdir / "final.cell")

    assert config.resolve_init_structure(outdir=outdir) == final


def test_resolve_init_structure_requires_final_cell_in_outdir(tmp_path):
    outdir = tmp_path / "out"
    outdir.mkdir()

    with pytest.raises(InputError, match="no final structure found"):
        config.resolve_init_structure(outdir=outdir)


def test_resolve_init_structure_requires_unique_or_prefixed_final_cell(tmp_path):
    outdir = tmp_path / "out"
    outdir.mkdir()
    first = _write_cell(outdir / "first.final.cell")
    second = _write_cell(outdir / "second.final.cell")

    with pytest.raises(InputError, match="multiple final structures"):
        config.resolve_init_structure(outdir=outdir)

    assert config.resolve_init_structure(outdir=outdir, prefix="first") == first

    with pytest.raises(InputError, match="no final structure for prefix"):
        config.resolve_init_structure(outdir=outdir, prefix="third")

    assert second.is_file()


def test_zero_atom_structure_requires_prefix(tmp_path):
    structure = _write_cell(tmp_path / "empty.cell", labels="Si", counts="0")
    species = ["Si:Si.UPF"]

    with pytest.raises(InputError, match="prefix must not be empty"):
        _build(tmp_path, structure_path=structure, species=species)

    document = _build(
        tmp_path,
        structure_path=structure,
        species=species,
        prefix="custom",
    )
    assert document["CTRL"]["PREFIX"] == "custom"


@pytest.mark.parametrize(
    ("species", "message"),
    [
        (["Si:Si.UPF"], "missing --species mapping"),
        (["Si:Si.UPF", "O:O.UPF", "H:H.UPF"], "not present in the structure"),
        (["Si:Si.UPF", "Si:other.UPF", "O:O.UPF"], "duplicate --species"),
        (["Si", "O:O.UPF"], "invalid --species"),
        (["Si:", "O:O.UPF"], "invalid --species"),
    ],
)
def test_species_mapping_validation(tmp_path, species, message):
    with pytest.raises(InputError, match=message):
        _build(tmp_path, species=species)


def test_relative_paths_from_output_config(tmp_path):
    structure_dir = tmp_path / "structure"
    structure_dir.mkdir()
    structure = _write_cell(structure_dir / "si.cell")
    output = tmp_path / "config" / "ares.toml"
    output.parent.mkdir()

    document = _build(
        tmp_path,
        structure_path=structure,
        pseudo_dir=tmp_path / "pot",
        output_path=output,
    )

    assert document["CTRL"]["STRUCT"] == "../structure/si.cell"
    assert document["CTRL"]["PPDIR"] == "../pot"
    assert document["SPEC"][0]["PSEUDO"] == "Si.UPF"


def test_spin_2_magnetization(tmp_path):
    document = _build(
        tmp_path,
        nspin=2,
        starting_magnetization=["Si:0.2", "O:0.4"],
    )

    assert document["SYS"]["NSPIN"] == 2
    assert document["SPEC"][0]["MAG"] == 0.2
    assert document["SPEC"][1]["MAG"] == 0.4
    assert "NONCOLIN" not in document["SYS"]


def test_spin_4_soc_and_angles(tmp_path):
    document = _build(
        tmp_path,
        nspin=4,
        lspinorb=True,
        starting_magnetization=["Si:0.2"],
        spin_angle=["Si:45:90"],
    )

    assert document["SYS"]["NSPIN"] == 4
    assert document["SYS"]["LSPINORB"] is True
    assert "NONCOLIN" not in document["SYS"]
    assert document["SPEC"][0]["MAG"] == 0.2
    assert document["SPEC"][0]["ANGLE1"] == 45.0
    assert document["SPEC"][0]["ANGLE2"] == 90.0


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"lspinorb": True}, "--lspinorb requires --nspin 4"),
        ({"nspin": 2, "lspinorb": True}, "--lspinorb requires --nspin 4"),
        ({"starting_magnetization": ["Si:0.2"]}, "requires --nspin 2 or 4"),
        ({"nspin": 1, "starting_magnetization": ["Si:0.2"]}, "requires --nspin 2 or 4"),
        ({"spin_angle": ["Si:45:90"]}, "requires --nspin 4"),
        ({"nspin": 2, "spin_angle": ["Si:45:90"]}, "requires --nspin 4"),
        ({"nspin": 2, "starting_magnetization": ["Si:0.2", "Si:0.3"]}, "duplicate"),
        ({"nspin": 2, "starting_magnetization": ["Unknown:0.2"]}, "unknown"),
        ({"nspin": 4, "spin_angle": ["Si:45"]}, "invalid --spin-angle"),
    ],
)
def test_spin_validation(tmp_path, overrides, message):
    with pytest.raises(InputError, match=message):
        _build(tmp_path, **overrides)


@pytest.mark.parametrize(
    ("input_dft", "xc_backend", "expected"),
    [
        ("pbe0", None, {"DFT": 2}),
        ("pbe", None, {"DFT": 1}),
        ("hse", None, {"DFT": "hse06"}),
        ("lda", None, {"DFT": "lda"}),
        ("428", "libxc", {"DFT": 428, "XCBACK": 1}),
        ("101,130", "libxc", {"DFT": [101, 130], "XCBACK": 1}),
        ("pbe0", "builtin", {"DFT": 2, "XCBACK": 0}),
        ("scan", "libxc", {"DFT": [263, 267], "XCBACK": 1}),
    ],
)
def test_xc_mapping(tmp_path, input_dft, xc_backend, expected):
    document = _build(tmp_path, input_dft=input_dft, xc_backend=xc_backend)
    system = document["SYS"]
    for key, value in expected.items():
        assert system[key] == value


@pytest.mark.parametrize(
    ("input_dft", "xc_backend", "message"),
    [
        ("scan", None, "requires --xc-backend libxc"),
        ("r2scan", "builtin", "requires --xc-backend libxc"),
        ("428", None, "input_dft"),
        ("not-a-functional", None, "input_dft"),
        ("101,130", None, "input_dft"),
        ("101,130,1", "libxc", "invalid --input-dft pair"),
        ("pbe0", "unknown", "unsupported XC backend"),
    ],
)
def test_xc_validation(tmp_path, input_dft, xc_backend, message):
    with pytest.raises(InputError, match=message):
        _build(tmp_path, input_dft=input_dft, xc_backend=xc_backend)


@pytest.mark.parametrize(
    ("input_dft", "xc_backend"),
    [
        ("pbe0", None),
        ("hse", "builtin"),
        ("b3lyp", "libxc"),
        ("428", "libxc"),
    ],
)
def test_hybrid_adds_disabled_symmetry(tmp_path, input_dft, xc_backend):
    document = _build(tmp_path, input_dft=input_dft, xc_backend=xc_backend)
    assert document["SYMMET"] == {"SYMM": False}


def test_semilocal_xc_keeps_enabled_symmetry(tmp_path):
    assert _build(tmp_path, input_dft="pbe")["SYMMET"] == {"SYMM": True}


@pytest.mark.parametrize(
    ("recipe", "code"),
    [
        ("none", 0),
        ("d3-zero", 2),
        ("d3-zero-atm", 3),
        ("d3-bj", 4),
        ("d3-bj-atm", 5),
        ("d3m-zero", 6),
        ("d3m-zero-atm", 7),
        ("d3m-bj", 8),
        ("d3m-bj-atm", 9),
    ],
)
def test_vdw_mapping(tmp_path, recipe, code):
    system = _build(tmp_path, vdw_correction=recipe).get("SYS", {})
    if recipe == "none":
        assert "VDWCORR" not in system
    else:
        assert system["VDWCORR"] == code


def test_vdw_defaults_to_none_and_rejects_d2(tmp_path):
    assert "VDWCORR" not in _build(tmp_path)["SYS"]
    assert "VDWCORR" not in _build(tmp_path, vdw_correction=None)["SYS"]

    with pytest.raises(InputError, match="unsupported vdW correction"):
        _build(tmp_path, vdw_correction="d2")


def test_dftu_species_atom_vpairs_and_options(tmp_path):
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("O-3d O-3d 1 2 0 0 0 0.1\n", encoding="utf-8")

    document = _build(
        tmp_path,
        hubbard=["Si:3d:0.35:0.05"],
        hubbard_atom=["1:p:0.1"],
        dftu_formulation="liechtenstein",
        dftu_projector="ortho-atomic",
        v_pairs=v_pairs,
    )

    assert document["ADV"]["DFTU"]["DFTUON"] is True
    assert document["ADV"]["DFTU"]["FORM"] == 1
    assert document["ADV"]["DFTU"]["UTPROJ"] == 1
    assert document["ADV"]["DFTU"]["VPAIRS"] == "v.pairs"
    assert document["ADV"]["DFTU"]["UHUBB"] == [
        {"SPECTYPE": "Si", "ORBITAL": "3d", "U": 0.35, "J": 0.05},
        {"ATOMS": [1], "ORBITAL": "p", "U": 0.1, "J": 0.0},
    ]


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"hubbard": ["Si:3d:0.1:0.2"]}, "J must not be greater than U"),
        ({"hubbard": ["Si:3d:-0.1"]}, "finite non-negative"),
        ({"hubbard": ["Si:3d:nan"]}, "finite"),
        ({"hubbard": ["H:3d:0.1"]}, "unknown Hubbard species"),
        ({"hubbard_atom": ["0:p:0.1"]}, "outside 1..4"),
        ({"hubbard_atom": ["5:p:0.1"]}, "outside 1..4"),
        ({"hubbard_atom": ["x:p:0.1"]}, "expected a 1-based integer"),
        ({"hubbard": ["Si:3d"]}, "expected TARGET:ORBITAL"),
        ({"dftu_formulation": "dudarev"}, r"DFT\+U/V options require"),
        ({"dftu_projector": "atomic"}, r"DFT\+U/V options require"),
    ],
)
def test_dftu_validation(tmp_path, overrides, message):
    with pytest.raises(InputError, match=message):
        _build(tmp_path, **overrides)


def test_dftu_vpairs_requires_hubbard_and_readable_file(tmp_path):
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("", encoding="utf-8")

    with pytest.raises(InputError, match=r"DFT\+U/V options require"):
        _build(tmp_path, v_pairs=v_pairs)

    with pytest.raises(FileIOError, match="does not exist"):
        _build(tmp_path, hubbard=["Si:3d:0.1"], v_pairs=tmp_path / "missing")


def test_ecut_erho_fft_and_validation(tmp_path):
    document = _build(
        tmp_path,
        ecut=30,
        erho=120,
        fft_grid=(24, 24, 24),
    )
    assert document["SYS"]["ECUT"] == 30.0
    assert document["SYS"]["ERHO"] == 120.0
    assert document["SYS"]["NR1"] == 24
    assert document["SYS"]["NR2"] == 24
    assert document["SYS"]["NR3"] == 24

    with pytest.raises(InputError, match="non-negative"):
        _build(tmp_path, ecut=-1)
    with pytest.raises(InputError, match="finite"):
        _build(tmp_path, erho=math.inf)
    with pytest.raises(InputError, match="three positive integers"):
        _build(tmp_path, fft_grid=(24, 24))
    with pytest.raises(InputError, match="three positive integers"):
        _build(tmp_path, fft_grid=(24, 0, 24))


def test_write_section_order_and_parseable_output(tmp_path):
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("", encoding="utf-8")
    output = tmp_path / "ares.toml"

    config.write_init_config(
        output_path=output,
        task="scf",
        structure_path=_write_cell(tmp_path / "si.cell"),
        kpoints_path=_write_kpoints(tmp_path / "kpoints.toml"),
        species=["Si:Si.UPF", "O:O.UPF"],
        pseudo_dir=tmp_path / "pot",
        nspin=2,
        input_dft="pbe0",
        hubbard=["Si:3d:0.1"],
        v_pairs=v_pairs,
    )
    text = output.read_text(encoding="utf-8")

    headings = [
        "[CTRL]",
        "[[SPEC]]",
        "[SYS]",
        "[ADV.DFTU]",
        "[[ADV.DFTU.UHUBB]]",
        "[SYMMET]",
        "[ELEC]",
        "[KPTS]",
        "[OUT]",
    ]
    assert text.count("[CTRL]") == 1
    assert [text.index(item) for item in headings] == sorted(text.index(item) for item in headings)
    parsed = toml.loads(text)
    assert parsed["SYS"]["NSPIN"] == 2
    assert "VDWCORR" not in parsed["SYS"]
    assert "vdw_correction" not in config.load(output)["system"]


def test_init_comments_describe_defaults_and_align(tmp_path):
    output = tmp_path / "ares.toml"
    config.write_init_config(
        output_path=output,
        task="scf",
        structure_path=_write_cell(tmp_path / "si.cell"),
        kpoints_path=_write_kpoints(tmp_path / "kpoints.toml"),
    )
    text = output.read_text(encoding="utf-8")
    lines = {line.split(" = ", 1)[0]: line for line in text.splitlines() if " = " in line}

    assert "# SCF energy convergence threshold (Ha)" in lines["CONV"]
    assert "# maximum SCF iterations" in lines["MAXSCF"]
    assert "# save final wavefunction" in lines["SAVEWFC"]
    assert "# k-point mode: 0=gamma" in lines["KMODE"]
    assert not any("VDWCORR" in line for line in text.splitlines())
    assert len({lines[key].index("#") for key in ("CONV", "MAXSCF", "BETA", "SAVEWFC")}) == 1


def test_init_comments_can_be_omitted(tmp_path):
    output = tmp_path / "ares.toml"
    config.write_init_config(
        output_path=output,
        task="scf",
        structure_path=_write_cell(tmp_path / "si.cell"),
        kpoints_path=_write_kpoints(tmp_path / "kpoints.toml"),
        comments=False,
    )

    text = output.read_text(encoding="utf-8")
    assert "CALC = 0" in text
    assert "# task code:" not in text


def test_init_comments_cover_optional_fields(tmp_path):
    output = tmp_path / "ares.toml"
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("", encoding="utf-8")
    kpoints = _write_kpoints(
        tmp_path / "automatic.toml",
        "[KPTS]\nKMODE = 1\nKGRID = [2, 2, 2]\nKSHIFT = [0.0, 0.0, 0.0]\n",
    )
    config.write_init_config(
        output_path=output,
        task="vc-relax",
        structure_path=_write_cell(tmp_path / "si.cell"),
        kpoints_path=kpoints,
        nspin=4,
        lspinorb=True,
        starting_magnetization=["Si:0.2", "O:0.3"],
        spin_angle=["Si:45:90"],
        input_dft="pbe0",
        xc_backend="builtin",
        vdw_correction="d3-bj",
        hubbard=["Si:3d:0.1"],
        hubbard_atom=["2:2p:0.2:0.05"],
        dftu_formulation="dudarev",
        dftu_projector="atomic",
        v_pairs=v_pairs,
        ecut=30.0,
        erho=120.0,
        fft_grid=(24, 24, 24),
    )
    text = output.read_text(encoding="utf-8")
    toml.loads(text)

    for key in (
        "NSPIN",
        "LSPINORB",
        "DFT",
        "XCBACK",
        "VDWCORR",
        "ECUT",
        "ERHO",
        "NR1",
        "IONDYN",
        "CELLDYN",
        "KGRID",
        "SAVEEIG",
        "DFTUON",
        "VPAIRS",
        "ATOMS",
        "U",
        "J",
    ):
        line = next(line for line in text.splitlines() if line.startswith(f"{key} = "))
        assert " # " in line, line


@pytest.mark.parametrize("task", ["scf", "relax", "vc-relax", "md"])
def test_generated_init_passes_local_config_check(tmp_path, task):
    output = tmp_path / "ares.toml"
    config.write_init_config(
        output_path=output,
        task=task,
        structure_path=_write_cell(tmp_path / "si.cell"),
        kpoints_path=_write_kpoints(tmp_path / "kpoints.toml"),
        species=["Si:Si.UPF", "O:O.UPF"],
        pseudo_dir=tmp_path / "pot",
    )

    report = config.check_config(output)

    assert report.ok


def test_write_output_safety(tmp_path):
    structure = _write_cell(tmp_path / "si.cell")
    output = tmp_path / "ares.toml"
    options = {
        "task": "scf",
        "structure_path": structure,
        "kpoints_path": _write_kpoints(tmp_path / "kpoints.toml"),
        "species": ["Si:Si.UPF", "O:O.UPF"],
        "pseudo_dir": tmp_path / "pot",
    }

    config.write_init_config(output_path=output, **options)
    original = output.read_bytes()
    with pytest.raises(FileIOError, match="already exists"):
        config.write_init_config(output_path=output, **options)
    assert output.read_bytes() == original

    output.write_text("old\n", encoding="utf-8")
    config.write_init_config(output_path=output, force=True, **options)
    assert output.read_text(encoding="utf-8") != "old\n"

    with pytest.raises(FileIOError, match="source structure"):
        config.write_init_config(output_path=structure, force=True, **options)
    assert structure.read_text(encoding="utf-8") == _cell_text()

    with pytest.raises(UsageError):
        config.write_init_config(output_path="-", **options)


def test_write_refuses_to_overwrite_vpairs(tmp_path):
    structure = _write_cell(tmp_path / "si.cell")
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("keep\n", encoding="utf-8")

    with pytest.raises(FileIOError, match="VPAIRS"):
        config.write_init_config(
            output_path=v_pairs,
            force=True,
            task="scf",
            structure_path=structure,
            kpoints_path=_write_kpoints(tmp_path / "kpoints.toml"),
            species=["Si:Si.UPF", "O:O.UPF"],
            pseudo_dir=tmp_path / "pot",
            hubbard=["Si:3d:0.1"],
            v_pairs=v_pairs,
        )
    assert v_pairs.read_text(encoding="utf-8") == "keep\n"


def test_write_refuses_to_overwrite_kpoints(tmp_path):
    structure = _write_cell(tmp_path / "si.cell")
    kpoints = _write_kpoints(tmp_path / "kpoints.toml")

    with pytest.raises(FileIOError, match="k-points fragment"):
        config.write_init_config(
            output_path=kpoints,
            force=True,
            task="scf",
            structure_path=structure,
            kpoints_path=kpoints,
        )
    assert kpoints.read_text(encoding="utf-8") == "[KPTS]\nKMODE = 0\n"


def test_vocabulary_vdw_recipe_names():
    assert vocabulary.vdw_recipe_code("d3-bj") == 4
    assert vocabulary.vdw_recipe_code("D3-BJ") == 4
    assert "d2" not in vocabulary.VDW_D3_RECIPE_NAMES
    assert "none" in vocabulary.VDW_D3_RECIPE_NAMES


def test_vc_relax_cell_dofree(tmp_path):
    document = _build(tmp_path, task="vc-relax", cell_dofree="2dxy")

    assert document["LATT"]["CELLDOF"] == 10
    with pytest.raises(InputError, match="only valid with --task vc-relax"):
        _build(tmp_path, task="scf", cell_dofree="2dxy")
    with pytest.raises(InputError, match="unsupported cell_dofree"):
        _build(tmp_path, task="vc-relax", cell_dofree="invalid")
