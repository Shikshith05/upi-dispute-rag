"""Tests that load the real model. They check that summaries find the right rule."""

from datetime import date
from pathlib import Path

from search import embed_summary, find_rules, load_chunks, load_model, rank_by_meaning

CHUNKS = load_chunks(Path(__file__).parent.parent / "backend" / "chunks.jsonl")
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


def test_model_is_loaded_once_and_rule_vectors_are_reused():
    assert load_model() is load_model()
    first = embed_summary(CHUNKS[0]["summary"])
    assert embed_summary(CHUNKS[0]["summary"]) is first


def test_meaning_scores_are_sorted_cosine_similarities():
    pairs = rank_by_meaning("I shared my OTP", CHUNKS)
    scores = [score for _, score in pairs]
    assert len(pairs) == len(CHUNKS)
    assert scores == sorted(scores, reverse=True)
    assert all(-1 <= score <= 1 for score in scores)


def test_a_rule_is_most_similar_to_itself():
    rule = CHUNKS[-1]
    best_rule, score = rank_by_meaning(rule["summary"], CHUNKS)[0]
    assert best_rule["id"] == rule["id"]
    assert score > 0.99
