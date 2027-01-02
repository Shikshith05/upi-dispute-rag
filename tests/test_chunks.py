"""Tests for the rules file: every rule must be complete and its summary must stand alone."""

import re
from datetime import date
from pathlib import Path

from options import FAILED_PAYMENTS, PROBLEMS
from search import load_chunks

CHUNKS = load_chunks(Path(__file__).parent.parent / "backend" / "chunks.jsonl")


def test_every_rule_has_its_own_id():
    ids = [chunk["id"] for chunk in CHUNKS]
    assert ids
    assert len(set(ids)) == len(ids)


def test_every_problem_has_a_rule():
    assert {chunk["problem"] for chunk in CHUNKS} == set(PROBLEMS)


def test_every_rule_has_text_summary_source_and_link():
    for chunk in CHUNKS:
        for field in ("text", "summary", "source"):
            assert chunk[field].strip(), f"{chunk['id']} has no {field}"
        assert chunk["url"].startswith("https://")


def test_summaries_do_not_point_to_other_places():
    for chunk in CHUNKS:
        assert not re.search(r"\b(table|paragraph|para|clause|annex)\b", chunk["summary"], re.I)


def test_dates_are_real_and_in_order():
    for chunk in CHUNKS:
        start = date.fromisoformat(chunk["start"])
        if chunk["end"] is not None:
            assert start <= date.fromisoformat(chunk["end"])


def test_late_report_summary_has_the_table_amounts():
    for chunk in CHUNKS:
        if chunk["id"].startswith("fraud-late-report"):
            for amount in ("₹5,000", "₹10,000", "₹25,000"):
                assert amount in chunk["summary"]


def test_daily_rules_agree_with_their_official_text():
    daily_rules = [chunk for chunk in CHUNKS if chunk["problem"] in FAILED_PAYMENTS]
    assert daily_rules
    for chunk in daily_rules:
        assert f"beyond T + {chunk['days_allowed']} day" in chunk["text"]
        assert f"₹{chunk['rupees_per_day']}/- per day" in chunk["text"]


def test_other_rules_have_no_daily_amount():
    for chunk in CHUNKS:
        if chunk["problem"] not in FAILED_PAYMENTS:
            assert "rupees_per_day" not in chunk and "days_allowed" not in chunk
