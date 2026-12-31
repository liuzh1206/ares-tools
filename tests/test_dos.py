"""ARES DOS/PDOS parsing and Dataset conversion tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_INPUT, ArtifactError, InputError
from ares_tools.results.dos import (
    DosData,
    PdosChannel,
    PdosData,
    PdosRow,
    read_projected,
    read_total,
    to_dataset,
    to_wide_dataset,
)

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SI_DOS = FIXTURES / "pdos_si_gamma" / "ares.dos.dat"
SI_PDOS = FIXTURES / "pdos_si_gamma" / "ares.pdos.dat"
SPIN_DOS = FIXTURES / "pdos_o2_spin" / "ares.dos.dat"
SPIN_PDOS = FIXTURES / "pdos_o2_spin" / "ares.pdos.dat"

_DOS_SCALAR_TEXT = (
    "# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV\n"
    "# energy_ha\tenergy_ev\tdos_states_per_ev\tintegrated_states\n"
    "0.0\t0.0\t1.0\t0.5\n"
)
_PDOS_SCALAR_TEXT = (
    "# ARES PDOS schema=1 energy_units=Ha,eV dos_unit=states/eV\n"
    "# spilling=1.0e-3\n"
    "# channel_angles=scalar:l,m|spin_orbit:l,j,m_j (j and m_j are half-integers)\n"
    '# channel=1 atom=1 species=1 orbital=1 l=0 j=0.5 m_j=0.5 label="s1/2"\n'
    '# channel=2 atom=1 species=1 orbital=2 l=1 j=1.5 m_j=-0.5 label=""\n'
    "# energy_ha\tenergy_ev\ttotal_states_per_ev\tchannel_1\tchannel_2\n"
    "0.0\t0.0\t3.0\t1.0\t2.0\n"
)


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _single_channel_pdos(s_z: float | None) -> PdosData:
    return PdosData(
        schema=1,
        target_fermi_energy_ha=None,
        target_fermi_energy_ev=None,
        source_fermi_energy_ha=None,
        source_fermi_energy_ev=None,
        target_fermi_up_ev=None,
        target_fermi_down_ev=None,
        spilling=0.0,
        channel_angles=None,
        nspin=2,
        channels=(
            PdosChannel(
                channel=1,
                atom=1,
                species=1,
                orbital=1,
                angular_momentum=0,
                m=1,
                j=None,
                m_j=None,
                s_z=s_z,
                label="s",
            ),
        ),
        rows=(
            PdosRow(
                energy_ha=0.0,
                energy_ev=0.0,
                total_states_per_ev=1.0,
                channel_values=(1.0,),
                dos_up_states_per_ev=1.0,
                dos_down_states_per_ev=0.0,
            ),
        ),
    )


def test_read_total_scalar_real():
    data = read_total(SI_DOS)

    assert isinstance(data, DosData)
    assert data.schema == 1
    assert data.nspin == 1
    assert data.target_fermi_energy_ha == pytest.approx(0.293052580160196)
    assert data.target_fermi_energy_ev == pytest.approx(7.9743669491224525)
    assert data.source_fermi_energy_ha == pytest.approx(0.29305229735446225)
    assert data.source_fermi_energy_ev == pytest.approx(7.9743592535864)
    assert data.target_fermi_up_ev is None
    assert data.target_fermi_down_ev is None
    assert len(data.rows) == 41
    row = data.rows[9]
    assert row.energy_ha == pytest.approx(-0.20212127196610247)
    assert row.energy_ev == pytest.approx(-5.5)
    assert row.dos_states_per_ev == pytest.approx(0.04548779482237069)
    assert row.integrated_states == pytest.approx(0.022743897411185345)
    assert row.dos_up_states_per_ev is None
    assert row.dos_down_states_per_ev is None
    assert data.rows[-1].integrated_states == pytest.approx(9.05820390347041)


def test_read_total_spin_real():
    data = read_total(SPIN_DOS)

    assert data.nspin == 2
    assert data.target_fermi_energy_ha == pytest.approx(-0.2887564391287175)
    assert data.target_fermi_energy_ev == pytest.approx(-7.857462996147655)
    assert data.source_fermi_energy_ha == pytest.approx(-0.2887704956510988)
    assert data.source_fermi_energy_ev == pytest.approx(-7.8578454936074476)
    assert data.target_fermi_up_ev == pytest.approx(-5.0873860268440545)
    assert data.target_fermi_down_ev == pytest.approx(-10.627539965451257)
    assert len(data.rows) == 61
    row = data.rows[7]
    assert row.energy_ev == pytest.approx(-6.5)
    assert row.dos_states_per_ev == pytest.approx(2.074743584522799e-09)
    assert row.dos_up_states_per_ev == pytest.approx(2.074743584522799e-09)
    assert row.dos_down_states_per_ev == 0.0
    assert data.rows[-1].integrated_states == pytest.approx(13.51111225445326)


def test_read_projected_scalar_real():
    data = read_projected(SI_PDOS)

    assert isinstance(data, PdosData)
    assert data.schema == 1
    assert data.nspin == 1
    assert data.spilling == pytest.approx(0.0008791345656551375)
    assert data.channel_angles is None
    assert len(data.channels) == 32
    assert len(data.rows) == 41
    first = data.channels[0]
    assert first.channel == 1
    assert first.atom == 1
    assert first.species == 1
    assert first.orbital == 1
    assert first.angular_momentum == 0
    assert first.m == 1
    assert first.j is None
    assert first.m_j is None
    assert first.s_z is None
    assert first.label == "3s"
    last = data.channels[-1]
    assert last.channel == 32
    assert last.atom == 2
    assert last.angular_momentum == 3
    assert last.label == "4f"
    row = data.rows[9]
    assert row.energy_ev == pytest.approx(-5.5)
    assert row.total_states_per_ev == pytest.approx(0.04548779482237069)
    assert row.channel_values[:4] == pytest.approx(
        (
            0.022684242712321175,
            1.289473845043e-07,
            5.614737024641181e-08,
            5.590957229691411e-12,
        )
    )
    assert row.dos_up_states_per_ev is None
    assert row.dos_down_states_per_ev is None


def test_read_projected_spin_real():
    data = read_projected(SPIN_PDOS)

    assert data.nspin == 2
    assert data.spilling == pytest.approx(0.012577586289825415)
    assert data.channel_angles is None
    assert len(data.channels) == 16
    assert len(data.rows) == 61
    first = data.channels[0]
    assert first.s_z == 0.5
    assert first.label == "2S"
    last = data.channels[-1]
    assert last.channel == 16
    assert last.s_z == -0.5
    assert last.label == "2P"
    row = data.rows[7]
    assert row.energy_ev == pytest.approx(-6.5)
    assert row.total_states_per_ev == pytest.approx(2.074743584522799e-09)
    assert row.dos_up_states_per_ev == pytest.approx(2.074743584522799e-09)
    assert row.dos_down_states_per_ev == 0.0
    assert len(row.channel_values) == 16


def test_to_dataset_dos_scalar():
    dataset = to_dataset(read_total(SI_DOS))

    assert dataset.schema == 1
    assert dataset.kind == "dos"
    assert [column.name for column in dataset.columns] == [
        "energy_ha",
        "energy_ev",
        "dos_states_per_ev",
        "integrated_states",
    ]
    assert [column.unit for column in dataset.columns] == [
        "Ha",
        "eV",
        "states/eV",
        "states",
    ]
    assert dataset.metadata["source_format"] == "dos"
    assert dataset.metadata["source_schema"] == 1
    assert dataset.metadata["spin_channels"] == [1]
    assert dataset.metadata["nspin"] == 1
    assert dataset.metadata["spin_polarized"] is False
    assert dataset.metadata["target_fermi_energy_ha"] == pytest.approx(0.293052580160196)
    assert len(dataset.rows) == 41
    assert dataset.rows[9] == (
        -0.20212127196610247,
        -5.5,
        0.04548779482237069,
        0.022743897411185345,
    )


def test_to_dataset_dos_spin_all():
    dataset = to_dataset(read_total(SPIN_DOS))

    assert [column.name for column in dataset.columns] == [
        "energy_ha",
        "energy_ev",
        "dos_states_per_ev",
        "integrated_states",
        "dos_up_states_per_ev",
        "dos_down_states_per_ev",
    ]
    assert dataset.metadata["spin_channels"] == [1, 2]
    assert dataset.metadata["nspin"] == 2
    assert dataset.metadata["spin_polarized"] is True
    assert dataset.metadata["target_fermi_up_ev"] == pytest.approx(-5.0873860268440545)
    assert dataset.metadata["target_fermi_down_ev"] == pytest.approx(-10.627539965451257)
    assert dataset.rows[7][4] == pytest.approx(2.074743584522799e-09)
    assert dataset.rows[7][5] == 0.0


@pytest.mark.parametrize(
    ("spin", "column_name"),
    [
        ("up", "dos_up_states_per_ev"),
        ("down", "dos_down_states_per_ev"),
    ],
)
def test_to_dataset_dos_spin_selection(spin, column_name):
    source = read_total(SPIN_DOS)
    dataset = to_dataset(source, spin=spin)

    assert [column.name for column in dataset.columns] == [
        "energy_ha",
        "energy_ev",
        column_name,
    ]
    assert dataset.metadata["spin_channels"] == [1 if spin == "up" else 2]
    assert dataset.metadata["nspin"] == 2
    assert dataset.metadata["spin_polarized"] is True
    assert len(dataset.rows) == 61
    assert dataset.rows[7][2] == pytest.approx(getattr(source.rows[7], column_name))
    assert dataset.rows[-1][2] == pytest.approx(0.0)


@pytest.mark.parametrize("data", [read_total(SI_DOS), read_projected(SI_PDOS)])
@pytest.mark.parametrize("spin", ["up", "down"])
def test_to_dataset_scalar_rejects_spin_selection(data, spin):
    with pytest.raises(InputError, match="not spin-polarized") as error:
        to_dataset(data, spin=spin)

    assert error.value.exit_code == EXIT_INPUT


def test_to_dataset_pdos_scalar():
    dataset = to_dataset(read_projected(SI_PDOS))

    assert dataset.kind == "pdos"
    assert len(dataset.columns) == 35
    assert [column.name for column in dataset.columns[:4]] == [
        "energy_ha",
        "energy_ev",
        "total_states_per_ev",
        "channel_1",
    ]
    assert dataset.columns[-1].name == "channel_32"
    assert dataset.columns[2].unit == "states/eV"
    assert dataset.metadata["source_format"] == "pdos"
    assert dataset.metadata["spin_channels"] == [1]
    assert dataset.metadata["nspin"] == 1
    assert dataset.metadata["spin_polarized"] is False
    assert dataset.metadata["spilling"] == pytest.approx(0.0008791345656551375)
    assert dataset.metadata["channel_angles"] is None
    assert len(dataset.metadata["channels"]) == 32
    assert dataset.metadata["channels"][0] == {
        "channel": 1,
        "atom": 1,
        "species": 1,
        "orbital": 1,
        "l": 0,
        "m": 1,
        "j": None,
        "m_j": None,
        "s_z": None,
        "label": "3s",
    }
    assert len(dataset.rows) == 41


def test_to_dataset_pdos_spin_all():
    dataset = to_dataset(read_projected(SPIN_PDOS))

    assert dataset.kind == "pdos"
    assert len(dataset.columns) == 21
    assert dataset.columns[-2].name == "dos_up_states_per_ev"
    assert dataset.columns[-1].name == "dos_down_states_per_ev"
    assert dataset.metadata["spin_channels"] == [1, 2]
    assert dataset.metadata["nspin"] == 2
    assert dataset.metadata["spin_polarized"] is True
    assert len(dataset.metadata["channels"]) == 16
    assert dataset.metadata["channels"][0]["s_z"] == 0.5
    assert dataset.metadata["channels"][-1]["s_z"] == -0.5


def test_to_dataset_pdos_spin_selection():
    source = read_projected(SPIN_PDOS)
    up = to_dataset(source, spin="up")
    down = to_dataset(source, spin="down")

    assert [column.name for column in up.columns] == [
        "energy_ha",
        "energy_ev",
        "channel_1",
        "channel_2",
        "channel_3",
        "channel_4",
        "channel_5",
        "channel_6",
        "channel_7",
        "channel_8",
        "dos_up_states_per_ev",
    ]
    assert [column.name for column in down.columns] == [
        "energy_ha",
        "energy_ev",
        "channel_9",
        "channel_10",
        "channel_11",
        "channel_12",
        "channel_13",
        "channel_14",
        "channel_15",
        "channel_16",
        "dos_down_states_per_ev",
    ]
    assert up.metadata["spin_channels"] == [1]
    assert down.metadata["spin_channels"] == [2]
    assert [channel["channel"] for channel in up.metadata["channels"]] == list(range(1, 9))
    assert [channel["channel"] for channel in down.metadata["channels"]] == list(range(9, 17))
    assert up.rows[7][2] == pytest.approx(source.rows[7].channel_values[0])
    assert up.rows[7][-1] == pytest.approx(source.rows[7].dos_up_states_per_ev)
    assert down.rows[7][-1] == pytest.approx(source.rows[7].dos_down_states_per_ev)
    assert all(column.unit in (None, "Ha", "eV", "states/eV") for column in up.columns)


def test_to_dataset_pdos_spin_requires_matching_channels():
    with pytest.raises(InputError, match="not all spin-resolved"):
        to_dataset(_single_channel_pdos(None), spin="up")

    with pytest.raises(InputError, match="no PDOS channels match"):
        to_dataset(_single_channel_pdos(0.5), spin="down")


def test_to_dataset_rejects_unknown_spin():
    with pytest.raises(InputError, match="spin must be"):
        to_dataset(read_total(SI_DOS), spin="left")


def test_to_wide_dataset_dos():
    data = read_total(SI_DOS)

    dataset = to_wide_dataset(data)

    assert [column.name for column in dataset.columns] == ["energy_ev", "dos"]
    assert [column.unit for column in dataset.columns] == ["eV", "states/eV"]
    assert dataset.metadata["layout"] == "wide"
    assert dataset.metadata["energy_reference"] == "absolute"
    assert len(dataset.rows) == 41
    assert dataset.rows[0][0] == pytest.approx(data.rows[0].energy_ev)
    assert dataset.rows[0][1] == pytest.approx(data.rows[0].dos_states_per_ev)


def test_to_wide_dataset_dos_spin():
    data = read_total(SPIN_DOS)

    dataset = to_wide_dataset(data)

    assert [column.name for column in dataset.columns] == [
        "energy_ev",
        "dos_up",
        "dos_down",
    ]
    assert len(dataset.rows) == 61
    assert dataset.rows[0][1] == pytest.approx(data.rows[0].dos_up_states_per_ev)
    assert dataset.rows[0][2] == pytest.approx(data.rows[0].dos_down_states_per_ev)


def test_to_wide_dataset_dos_spin_selection():
    up = to_wide_dataset(read_total(SPIN_DOS), spin="up")

    assert [column.name for column in up.columns] == ["energy_ev", "dos"]
    assert up.metadata["spin_channels"] == [1]
    assert up.rows[0][1] == pytest.approx(read_total(SPIN_DOS).rows[0].dos_up_states_per_ev)


def test_to_wide_dataset_pdos():
    data = read_projected(SI_PDOS)

    dataset = to_wide_dataset(data)

    assert dataset.kind == "pdos"
    assert [column.name for column in dataset.columns[:3]] == [
        "energy_ev",
        "channel_1",
        "channel_2",
    ]
    assert len(dataset.columns) == 33
    assert len(dataset.rows) == 41
    assert dataset.rows[0][1] == pytest.approx(data.rows[0].channel_values[0])


def test_to_wide_dataset_pdos_spin_selection():
    up = to_wide_dataset(read_projected(SPIN_PDOS), spin="up")

    assert len(up.columns) == 10
    assert up.columns[1].name == "channel_1"
    assert up.columns[8].name == "channel_8"
    assert up.columns[-1].name == "dos_up"
    assert up.metadata["spin_channels"] == [1]


def test_to_wide_dataset_dos_relative_to_fermi():
    data = read_total(SI_DOS)
    fermi = data.target_fermi_energy_ev

    dataset = to_wide_dataset(data, relative_to_fermi=True)

    assert dataset.metadata["energy_reference"] == "fermi"
    assert dataset.metadata["fermi_energy_ev"] == pytest.approx(fermi)
    assert dataset.rows[0][0] == pytest.approx(data.rows[0].energy_ev - fermi)


def test_read_kind_mismatch(tmp_path):
    with pytest.raises(ArtifactError, match="expected an ARES DOS file") as error:
        read_total(SPIN_PDOS)
    assert error.value.exit_code == EXIT_ARTIFACT

    with pytest.raises(ArtifactError, match="expected an ARES PDOS file"):
        read_projected(SI_DOS)


def test_read_missing_file_is_an_artifact_error(tmp_path):
    with pytest.raises(ArtifactError, match="not found") as error:
        read_total(tmp_path / "missing.dat")

    assert error.value.exit_code == EXIT_ARTIFACT


def test_read_invalid_utf8_is_an_artifact_error(tmp_path):
    path = tmp_path / "bad.dat"
    path.write_bytes(b"\xff\xfe")

    with pytest.raises(ArtifactError, match="not valid UTF-8"):
        read_total(path)


def test_read_unknown_format(tmp_path):
    path = _write(tmp_path, "bad.dat", "# something else\n")

    with pytest.raises(ArtifactError, match="unsupported ARES DOS/PDOS file"):
        read_total(path)


def test_read_projected_optional_channel_angles_and_j_mj(tmp_path):
    path = _write(tmp_path, "soc.pdos.dat", _PDOS_SCALAR_TEXT)
    data = read_projected(path)

    assert data.channel_angles == "scalar:l,m|spin_orbit:l,j,m_j (j and m_j are half-integers)"
    assert data.nspin == 1
    assert data.channels[0].j == 0.5
    assert data.channels[0].m_j == 0.5
    assert data.channels[0].m is None
    assert data.channels[0].label == "s1/2"
    assert data.channels[1].j == 1.5
    assert data.channels[1].m_j == -0.5
    assert data.channels[1].label is None
    assert data.spilling == pytest.approx(1.0e-3)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            _DOS_SCALAR_TEXT.replace("schema=1", "schema=2"),
            "unsupported ARES DOS schema 2",
        ),
        (
            _DOS_SCALAR_TEXT.replace("energy_units=Ha,eV", "energy_units=Ry"),
            "energy_units",
        ),
        (
            _DOS_SCALAR_TEXT.replace("dos_unit=states/eV", "dos_unit=states/Ha"),
            "dos_unit",
        ),
        (
            _DOS_SCALAR_TEXT.replace(
                "# energy_ha\tenergy_ev\tdos_states_per_ev\tintegrated_states",
                "# energy_ha\tenergy_ev\tdos_states_per_ev",
            ),
            "unexpected DOS column header",
        ),
        (
            "# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV\n"
            "# energy_ha\tenergy_ev\tdos_states_per_ev\tintegrated_states\n"
            "0.0\t0.0\t1.0\n",
            "expected 4 columns, got 3",
        ),
        (
            "# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV\n"
            "# energy_ha\tenergy_ev\tdos_states_per_ev\tintegrated_states\n"
            "0.0\t0.0\tnan\t0.5\n",
            "expected a finite number",
        ),
        (
            "# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV\n",
            "missing DOS column header",
        ),
        (
            "# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV\n"
            "# energy_ha\tenergy_ev\tdos_states_per_ev\tintegrated_states\n",
            "DOS file has no data rows",
        ),
    ],
)
def test_invalid_dos_files(tmp_path, text, message):
    path = _write(tmp_path, "bad.dos.dat", text)

    with pytest.raises(ArtifactError, match=message):
        read_total(path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            _PDOS_SCALAR_TEXT.replace("schema=1", "schema=2"),
            "unsupported ARES PDOS schema 2",
        ),
        (
            _PDOS_SCALAR_TEXT.replace("energy_units=Ha,eV", "energy_units=Ry"),
            "energy_units",
        ),
        (
            _PDOS_SCALAR_TEXT.replace("dos_unit=states/eV", "dos_unit=states/Ha"),
            "dos_unit",
        ),
        (
            _PDOS_SCALAR_TEXT.replace(
                '# channel=2 atom=1 species=1 orbital=2 l=1 j=1.5 m_j=-0.5 label=""\n',
                "",
            ),
            "unexpected PDOS column header",
        ),
        (
            _PDOS_SCALAR_TEXT.replace("channel=2", "channel=3"),
            "expected channel 2, got 3",
        ),
        (
            _PDOS_SCALAR_TEXT.replace("atom=1", "atom=one", 1),
            "expected an integer",
        ),
        (
            _PDOS_SCALAR_TEXT.replace("# spilling=1.0e-3\n", "# spilling=nan\n"),
            "expected a finite number",
        ),
        (
            _PDOS_SCALAR_TEXT.replace(
                "0.0\t0.0\t3.0\t1.0\t2.0\n",
                "0.0\t0.0\t3.0\t1.0\n",
            ),
            "expected 5 columns, got 4",
        ),
        (
            _PDOS_SCALAR_TEXT.replace(
                "0.0\t0.0\t3.0\t1.0\t2.0\n",
                "0.0\t0.0\tnan\t1.0\t2.0\n",
            ),
            "expected a finite number",
        ),
        (
            _PDOS_SCALAR_TEXT.split("# channel=")[0]
            + "# energy_ha\tenergy_ev\ttotal_states_per_ev\n"
            + "0.0\t0.0\t3.0\n",
            "PDOS file declares no channels",
        ),
        (
            _PDOS_SCALAR_TEXT.split("# energy_ha")[0],
            "missing PDOS column header",
        ),
        (
            _PDOS_SCALAR_TEXT.split("# channel=")[0]
            + '# channel=1 atom=1 species=1 orbital=1 l=0 m=1 label="s"\n'
            + "# energy_ha\tenergy_ev\ttotal_states_per_ev\tchannel_1\n",
            "PDOS file has no data rows",
        ),
    ],
)
def test_invalid_pdos_files(tmp_path, text, message):
    path = _write(tmp_path, "bad.pdos.dat", text)

    with pytest.raises(ArtifactError, match=message):
        read_projected(path)
