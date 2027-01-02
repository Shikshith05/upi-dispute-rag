"""Tests for the compensation amounts in calculate.py."""

from datetime import date
from pathlib import Path

import pytest

from calculate import compensation, compensation_note
from search import load_chunks

PERSON = "P2P_NOT_CREDITED"
SHOP = "P2M_NOT_CONFIRMED"
TODAY = date(2027, 3, 1)
RULES = {rule["id"]: rule for rule in load_chunks(Path(__file__).parent.parent / "chunks.jsonl")}


def test_person_returned_after_five_days_gets_400():
    assert compensation(PERSON, date(2027, 1, 5), date(2027, 1, 10), TODAY) == 400


def test_shop_returned_after_five_days_gets_0():
    assert compensation(SHOP, date(2027, 1, 5), date(2027, 1, 10), TODAY) == 0


def test_person_returned_on_time_gets_0():
    assert compensation(PERSON, date(2027, 1, 5), date(2027, 1, 6), TODAY) == 0


def test_returned_early_is_never_negative():
    assert compensation(SHOP, date(2027, 1, 5), date(2027, 1, 5), TODAY) == 0


def test_one_day_late_gets_100():
    assert compensation(PERSON, date(2027, 1, 5), date(2027, 1, 7), TODAY) == 100
    assert compensation(SHOP, date(2027, 1, 5), date(2027, 1, 11), TODAY) == 100


def test_not_returned_yet_counts_up_to_today():
    today = date(2027, 1, 9)
    assert compensation(PERSON, date(2027, 1, 5), None, today) == 300


def test_month_end():
    # Due on 2 February, returned on 4 February: 2 days late.
    assert compensation(SHOP, date(2027, 1, 28), date(2027, 2, 4), TODAY) == 200


def test_returned_before_paid_gives_error():
    with pytest.raises(ValueError, match="before the payment date"):
        compensation(PERSON, date(2027, 1, 5), date(2027, 1, 4), TODAY)


def test_payment_in_the_future_gives_error():
    with pytest.raises(ValueError, match="in the future"):
        compensation(PERSON, date(2027, 1, 5), None, date(2027, 1, 4))


def test_problem_without_daily_compensation_gives_error():
    with pytest.raises(ValueError, match="No daily compensation rule"):
        compensation("FRAUD", date(2027, 1, 5), None, TODAY)


def test_note_cites_the_paragraphs_of_the_rule_that_was_used():
    old, new = compensation_note(RULES["p2p-2019"]), compensation_note(RULES["p2p-2026"])
    assert "Annex, paragraph 1(a)" in old and "paragraph 5" in old
    assert "4.4(a)" not in old and "4.8" not in old
    assert "paragraph 4.4(a)" in new and "paragraph 4.8" in new
    assert "Annex" not in new


def test_note_without_known_paragraphs_has_no_numbers():
    note = compensation_note({"problem": "P2P_NOT_CREDITED"})
    assert "paragraph" not in note
    assert "Ask your bank" in note


def test_shop_rule_has_no_note():
    assert compensation_note(RULES["p2m-2026"]) == ""
