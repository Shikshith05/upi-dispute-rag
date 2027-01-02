"""Tests for the BM25 keyword search."""

import math

import pytest

from keyword_search import bm25_scores, split_words, word_rarity


def test_words_are_lower_case_without_common_words():
    assert split_words("My OTP was shared, and I lost ₹500!") == ["otp", "shared", "lost", "500"]


def test_text_with_the_word_wins():
    scores = bm25_scores("otp", ["you shared your otp", "the shop has no record"])
    assert scores[0] > 0
    assert scores[1] == 0


def test_rare_word_counts_more_than_common_word():
    texts = ["bank otp", "bank shop", "bank friend"]
    scores = bm25_scores("bank otp", texts)
    assert scores[0] > scores[1]
    assert bm25_scores("otp", texts)[0] > bm25_scores("bank", texts)[0]


def test_short_text_beats_long_text_with_the_same_match():
    scores = bm25_scores("otp", ["otp shared", "otp shared bank shop friend payment complaint"])
    assert scores[0] > scores[1]


def test_repeating_a_word_helps_less_each_time():
    # All three texts have 3 words, so only the number of repeats changes.
    one, two, three = bm25_scores("otp", ["otp x1 x2", "otp otp x1", "otp otp otp"])
    assert one < two < three
    assert three - two < two - one


def test_score_matches_the_formula_by_hand():
    # Both texts have 2 words, so the length penalty is 1. Count is 1, so the rest is 2.5 / 2.5.
    scores = bm25_scores("otp", ["otp shared", "shop paid"])
    assert scores[0] == pytest.approx(math.log(1 + 1.5 / 1.5))


def test_unknown_or_empty_question_scores_zero():
    assert bm25_scores("zebra", ["otp shared", "shop paid"]) == [0, 0]
    assert bm25_scores("", ["otp shared", "shop paid"]) == [0, 0]


def test_rarity_is_never_negative():
    assert word_rarity("bank", [{"bank": 1}, {"bank": 1}]) > 0
