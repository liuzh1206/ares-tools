"""CLI tests for structure editing commands."""

from __future__ import annotations

from pathlib import Path

from ares_tools.ares.structures import read_structure
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO

FIXTURE = Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"


def _copy_fixture(tmp_path: Path) -> Path:
    path = tmp_path / "ares.cell"
    path.write_bytes(FIXTURE.read_bytes())
    return path


def test_structure_supercell_cli(tmp_path):
    source = _copy_fixture(tmp_path)
    output = tmp_path / "super.cell"

    assert (
        main(["structure", "supercell", str(source), "-o", str(output), "--repeat", "2", "2", "1"])
        == 0
    )

    structure = read_structure(output)
    assert structure.natoms == 8
    assert structure.species_indices == (0, 0, 0, 0, 1, 1, 1, 1)


def test_structure_fix_axes_cli(tmp_path):
    source = _copy_fixture(tmp_path)
    output = tmp_path / "fixed.cell"

    assert (
        main(
            [
                "structure",
                "fix",
                str(source),
                "-o",
                str(output),
                "--atoms",
                "1",
                "--axes",
                "xz",
            ]
        )
        == 0
    )

    structure = read_structure(output)
    assert structure.movement_flags[0] == (False, True, False)
    assert structure.movement_flags[1] == (True, False, True)


def test_structure_vacuum_and_align_cli(tmp_path):
    source = _copy_fixture(tmp_path)
    vacuum_path = tmp_path / "vacuum.cell"
    vacuum_a_path = tmp_path / "vacuum-a.cell"
    align_path = tmp_path / "align.cell"

    assert (
        main(["structure", "vacuum", str(source), "-o", str(vacuum_path), "--thickness", "5"]) == 0
    )
    assert (
        main(
            [
                "structure",
                "vacuum",
                str(source),
                "-o",
                str(vacuum_a_path),
                "--thickness",
                "5",
                "--axis",
                "a",
            ]
        )
        == 0
    )
    assert main(["structure", "align-z", str(source), "-o", str(align_path)]) == 0

    vacuumed = read_structure(vacuum_path)
    vacuum_a = read_structure(vacuum_a_path)
    aligned = read_structure(align_path)
    assert vacuumed.lattice_angstrom[2][2] == 18.0
    assert vacuum_a.lattice_angstrom[0][0] == 14.0
    assert aligned.lattice_bohr == read_structure(source).lattice_bohr


def test_structure_output_safety_and_input_guard(tmp_path):
    source = _copy_fixture(tmp_path)
    output = tmp_path / "out.cell"
    output.write_text("old\n", encoding="utf-8")

    assert main(["structure", "align-z", str(source), "-o", str(output)]) == EXIT_IO
    assert output.read_text(encoding="utf-8") == "old\n"
    assert main(["structure", "align-z", str(source), "-o", str(output), "--force"]) == 0

    original = source.read_text(encoding="utf-8")
    assert main(["structure", "align-z", str(source), "-o", str(source), "--force"]) == EXIT_IO
    assert source.read_text(encoding="utf-8") == original


def test_structure_cli_rejects_invalid_atoms_and_axes(tmp_path):
    source = _copy_fixture(tmp_path)
    output = tmp_path / "out.cell"

    assert (
        main(
            [
                "structure",
                "fix",
                str(source),
                "-o",
                str(output),
                "--atoms",
                "9",
                "--axes",
                "xyz",
            ]
        )
        == EXIT_INPUT
    )
    assert (
        main(
            [
                "structure",
                "fix",
                str(source),
                "-o",
                str(output),
                "--atoms",
                "1",
                "--axes",
                "q",
            ]
        )
        == EXIT_INPUT
    )
    assert not output.exists()
