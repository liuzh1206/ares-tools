"""Tests for generated-input field comments."""

from __future__ import annotations

from ares_tools.ares import vocabulary
from ares_tools.ares.epc import EPC_INPUT_KEYS
from ares_tools.ares.input_comments import (
    EPC_COMMENT_COLUMN,
    EPC_KEY_COMMENTS,
    FIELD_COMMENT_COLUMN,
    PAO_FIELD_COMMENTS,
)


def test_comment_tables_cover_every_registered_key():
    pao_keys = {f"PAO.{upper}" for upper, _canonical in vocabulary.NAME_TABLE["pao"]}
    assert set(PAO_FIELD_COMMENTS) == pao_keys
    assert set(EPC_KEY_COMMENTS) == set(EPC_INPUT_KEYS)
    assert all(comment.strip() for comment in PAO_FIELD_COMMENTS.values())
    assert all(comment.strip() for comment in EPC_KEY_COMMENTS.values())


def test_comment_columns_match_ares_and_epc_layouts():
    assert FIELD_COMMENT_COLUMN == 32
    assert EPC_COMMENT_COLUMN == 40


def test_pao_numeric_enum_comments_explain_codes():
    expected = {
        "PAO.PAOMOD": ("0=off", "1=run", "2=files"),
        "PAO.PAOBAS": ("0=auto", "1=UPF", "2=generated"),
        "PAO.PAOSHF": ("0=projector", "1=overlap", "2=none"),
        "PAO.PAOBPR": ("0=minimal", "1=standard", "2=extended", "3=explicit"),
        "PAO.PAONSP": ("1 or 2",),
        "PAO.PAOPSO": ("0=auto", "1=UPF", "2=table"),
        "PAO.PAOTPM": ("0=berry", "4=spin_hall", "13=linear_response"),
        "PAO.PAOTPL": ("0=xy", "1=yz", "2=zx"),
        "PAO.PAOBRM": ("0=berry", "1=zak"),
        "PAO.PAOBKM": ("0=path", "1=track", "2=circle", "3=square"),
        "PAO.PAOSPR": ("0=off", "1=save", "2=load"),
        "PAO.PAORST": ("0=off", "1=save", "2=load"),
        "PAO.PAOLK": ("shc", "ahc", "ree", "cond"),
        "PAO.PAOJDK": ("gauss", "lorentz"),
    }
    for key, tokens in expected.items():
        comment = PAO_FIELD_COMMENTS[key]
        for token in tokens:
            assert token in comment, (key, token, comment)


def test_epc_enum_comments_name_allowed_values():
    expected = {
        "calcType": ("phonon", "elph", "superconductor"),
        "calcMethod": ("diagonal", "nondiagonal", "MAD", "McMillan", "Eliashberg"),
        "calcRun": ("preprocess", "postprocess"),
        "dftCode": ("vasp", "qe", "ares", "acnn"),
        "acousticSumRule": ("none", "simple", "crystal", "all"),
        "scfKPointsMode": ("spacing", "bvk", "folded"),
        "restart": ("none", "uv", "elph"),
        "elphWfcSource": ("nscf", "scf"),
        "elphWfcKPoints": ("full", "ibz"),
        "phononSelfEnergyMethod": ("double-delta", "finite-frequency"),
        "verbosity": ("low", "normal", "high", "debug"),
    }
    for key, tokens in expected.items():
        comment = EPC_KEY_COMMENTS[key]
        for token in tokens:
            assert token in comment, (key, token, comment)
