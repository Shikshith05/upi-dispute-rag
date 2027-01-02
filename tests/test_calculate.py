"""Tests for the compensation amounts in calculate.py."""

from datetime import date

import pytest

from calculate import compensation

PERSON = "P2P_NOT_CREDITED"
SHOP = "P2M_NOT_CONFIRMED"
TODAY = date(2027, 3, 1)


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
