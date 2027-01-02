"""Tests for the complaint letter."""

from datetime import date

from messages import NEXT_STEPS, write_complaint
from options import PROBLEMS

PAID = date(2027, 1, 5)
FOUR_DAYS_LATE = {"amount": 400, "late_days": 4, "rupees_per_day": 100}
TWO_DAYS_LATE = {"amount": 200, "late_days": 2, "rupees_per_day": 100}


def test_every_problem_has_next_steps():
    assert set(NEXT_STEPS) == set(PROBLEMS)


def test_missing_details_become_blanks():
    complaint = write_complaint("P2P_NOT_CREDITED", PAID)
    assert "[amount]" in complaint
    assert "[12-digit UPI reference]" in complaint


def test_money_not_back_asks_for_the_money():
    complaint = write_complaint("P2P_NOT_CREDITED", PAID, money=FOUR_DAYS_LATE)
    assert "Please return it" in complaint
    assert "₹400 so far" in complaint


def test_money_back_late_asks_only_for_compensation():
    complaint = write_complaint("P2M_NOT_CONFIRMED", PAID, returned_on=date(2027, 1, 12), money=TWO_DAYS_LATE)
    assert "Please return it" not in complaint
    assert "came back only on 12 January 2027" in complaint
    assert "this is ₹200." in complaint


def test_payment_that_is_not_late_yet_does_not_ask_for_compensation():
    assert "compensation" not in write_complaint("P2P_NOT_CREDITED", PAID)


def test_fraud_letter_does_not_claim_who_is_to_blame():
    complaint = write_complaint("FRAUD", PAID)
    assert "check who is liable" in complaint
    assert "₹100" not in complaint


def test_ignored_complaint_is_written_to_the_ombudsman():
    assert write_complaint("BANK_NOT_RESPONDING", PAID).startswith("To: The RBI Ombudsman")


def test_payment_to_a_person_asks_the_bank_who_receives_the_compensation():
    for returned_on in (None, date(2027, 1, 10)):
        complaint = write_complaint("P2P_NOT_CREDITED", PAID, returned_on, money=FOUR_DAYS_LATE)
        assert "pay any compensation due under RBI's rules, and confirm who will receive it" in complaint
        assert "₹400" in complaint


def test_payment_to_a_shop_does_not_ask_who_receives_it():
    complaint = write_complaint("P2M_NOT_CONFIRMED", PAID, money=TWO_DAYS_LATE)
    assert "₹100 per day of delay" in complaint
    assert "who will receive it" not in complaint
