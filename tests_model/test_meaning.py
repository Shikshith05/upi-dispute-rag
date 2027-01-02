"""Tests that load the real model. They check that summaries find the right rule."""

from datetime import date
from pathlib import Path

from search import find_rules, load_chunks

CHUNKS = load_chunks(Path(__file__).parent.parent / "chunks.jsonl")
NEW_YEAR = date(2027, 1, 1)


def test_friend_question_is_not_a_weak_match():
    question = "I sent money to my friend but they did not receive it"
    results = find_rules(CHUNKS, question, "P2P_NOT_CREDITED", "COMMERCIAL", NEW_YEAR)
    assert results[0][0]["id"] == "p2p-2026"
    assert results[0][1] > 0.45  # it was 0.245 with the official text


def test_otp_question_in_2027_finds_customer_negligence_first():
    question = "I shared my OTP with a caller and money was taken from my account"
    results = find_rules(CHUNKS, question, "FRAUD", "COMMERCIAL", NEW_YEAR)
    assert results[0][0]["id"] == "fraud-customer-negligence-2027"
