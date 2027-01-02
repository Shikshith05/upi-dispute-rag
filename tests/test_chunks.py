"""Tests for the rules file: every rule must be complete and its summary must stand alone."""

import re
from datetime import date
from pathlib import Path

from search import load_chunks

CHUNKS = load_chunks(Path(__file__).parent.parent / "chunks.jsonl")


def test_there_are_23_rules_with_different_ids():
    assert len(CHUNKS) == 23
    assert len({chunk["id"] for chunk in CHUNKS}) == 23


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
