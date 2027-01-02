"""Tests for the filter in search.py. None of these tests load the model."""

import sys
from datetime import date
from pathlib import Path

import pytest

from search import filter_chunks, find_rules, load_chunks

CHUNKS_PATH = Path(__file__).parent.parent / "backend" / "chunks.jsonl"
CHUNKS = load_chunks(CHUNKS_PATH)


def get_ids(chunks):
    return [chunk["id"] for chunk in chunks]


def test_fraud_on_last_day_of_2026_gets_only_old_rules():
    matches = filter_chunks(CHUNKS, "FRAUD", "COMMERCIAL", date(2026, 12, 31))
    assert get_ids(matches) == [
        "fraud-zero-liability-2025",
        "fraud-customer-negligence-2025",
        "fraud-late-report-2025",
        "fraud-refund-10-days-2025",
    ]


def test_fraud_on_first_day_of_2027_gets_only_new_rules():
    matches = filter_chunks(CHUNKS, "FRAUD", "COMMERCIAL", date(2027, 1, 1))
    assert get_ids(matches) == [
        "fraud-bank-fault-2027",
        "fraud-third-party-breach-2027",
        "fraud-customer-negligence-2027",
        "fraud-small-value-compensation-2027",
        "fraud-complaint-deadline-2027",
    ]


def test_end_day_is_included():
    matches = filter_chunks(CHUNKS, "P2M_NOT_CONFIRMED", "COMMERCIAL", date(2026, 12, 23))
    assert get_ids(matches) == ["p2m-2019"]


def test_rule_without_end_date_is_still_active():
    matches = filter_chunks(CHUNKS, "P2M_NOT_CONFIRMED", "COMMERCIAL", date(2035, 1, 1))
    assert get_ids(matches) == ["p2m-2026"]


def test_ombudsman_rule_uses_complaint_date():
    matches = filter_chunks(
        CHUNKS, "BANK_NOT_RESPONDING", "COMMERCIAL", date(2026, 6, 20), date(2026, 7, 5)
    )
    assert get_ids(matches) == ["ombudsman-2026"]


def test_ombudsman_rule_is_skipped_without_complaint_date():
    matches = filter_chunks(CHUNKS, "BANK_NOT_RESPONDING", "COMMERCIAL", date(2026, 7, 5))
    assert matches == []


def test_bank_type_must_match():
    # Local area banks had no fraud rules in our data before 2027.
    matches = filter_chunks(CHUNKS, "FRAUD", "LOCAL_AREA", date(2026, 12, 31))
    assert matches == []


def test_no_matching_rules_returns_empty_list_without_loading_model():
    results = find_rules(
        CHUNKS, "money not received", "P2P_NOT_CREDITED", "COMMERCIAL", date(2015, 1, 1)
    )
    assert results == []
    assert "sentence_transformers" not in sys.modules


def test_unknown_date_basis_gives_error():
    rule = {**CHUNKS[0], "date_basis": "birthday"}
    with pytest.raises(ValueError, match="date_basis"):
        filter_chunks([rule], "P2P_NOT_CREDITED", "COMMERCIAL", date(2026, 1, 1))
