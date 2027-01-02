"""Tests for merging two rankings. A fake model is used, so these are fast."""

import pytest

import search
from search import is_weak_match, merge_rankings, rank_by_keywords, rank_hybrid

RULES = [
    {"id": "otp", "summary": "you shared your otp"},
    {"id": "shop", "summary": "you paid a shop"},
    {"id": "late", "summary": "money came back late"},
]


def test_rrf_adds_one_over_sixty_plus_rank():
    merged = merge_rankings([["a", "b"], ["b"]])
    assert merged["a"] == pytest.approx(1 / 61)
    assert merged["b"] == pytest.approx(1 / 62 + 1 / 61)


def test_rule_in_both_lists_beats_rule_that_is_first_in_one():
    merged = merge_rankings([["a", "b"], ["b"]])
    assert merged["b"] > merged["a"]


def test_keyword_ranking_leaves_out_rules_with_no_shared_word():
    ranking = rank_by_keywords("otp", RULES, RULES)
    assert [chunk["id"] for chunk, _ in ranking] == ["otp"]


def fake_meaning(order):
    """Return a fake rank_by_meaning that always gives this order."""
    by_id = {rule["id"]: rule for rule in RULES}
    scores = [0.9, 0.5, 0.1]
    return lambda question, chunks: [(by_id[name], score) for name, score in zip(order, scores)]


def test_keywords_can_lift_a_rule_that_meaning_put_second(monkeypatch):
    monkeypatch.setattr(search, "rank_by_meaning", fake_meaning(["shop", "otp", "late"]))
    results = rank_hybrid("otp", RULES, RULES)
    assert [chunk["id"] for chunk, _ in results] == ["otp", "shop", "late"]
    assert results[0][1] == 0.5  # the score shown is still the meaning score


def test_meaning_order_is_kept_when_no_word_matches(monkeypatch):
    monkeypatch.setattr(search, "rank_by_meaning", fake_meaning(["late", "shop", "otp"]))
    results = rank_hybrid("zebra", RULES, RULES)
    assert [chunk["id"] for chunk, _ in results] == ["late", "shop", "otp"]


def test_weak_match_looks_at_the_best_score():
    assert is_weak_match([(RULES[0], 0.1), (RULES[1], 0.2)])
    assert not is_weak_match([(RULES[0], 0.1), (RULES[1], 0.6)])
