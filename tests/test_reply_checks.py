"""Tests for the checks on an LLM reply. Every reply here is fake."""

from pathlib import Path

import pytest

from reply_checks import (
    find_amounts,
    find_cited_ids,
    find_percentages,
    find_problem_in_reply,
    find_time_limits,
    says_who_gets_compensation,
)
from search import load_chunks

ALL_RULES = {rule["id"]: rule for rule in load_chunks(Path(__file__).parent.parent / "backend" / "chunks.jsonl")}
RULES = [ALL_RULES["p2p-2026"]]
FOUR_DAYS_LATE = {"amount": 400, "late_days": 4, "rupees_per_day": 100}
TWO_DAYS_LATE = {"amount": 200, "late_days": 2, "rupees_per_day": 100}
FRAUD_RULES = [ALL_RULES["fraud-customer-negligence-2027"], ALL_RULES["fraud-small-value-compensation-2027"]]
NO_TIME_LIMIT = "a time limit is not in the calculation or a cited rule"


def test_ids_are_found_with_and_without_brackets():
    assert find_cited_ids("See [p2p-2026, p2m-2026] and fraud-late-report-2017-coop.") == {
        "p2p-2026", "p2m-2026", "fraud-late-report-2017-coop",
    }


@pytest.mark.parametrize("text, amount", [
    ("₹25,000", 25000), ("Rs. 400", 400), ("Rs.400/-", 400), ("INR 400.50", 400.5),
    ("400 rupees", 400), ("₹25 lakh", 2500000), ("25 lakh rupees", 2500000), ("900/-", 900),
])
def test_amounts_are_read(text, amount):
    assert find_amounts(text) == {amount}


def test_reply_without_a_citation_is_rejected():
    assert find_problem_in_reply("You will get ₹400.", RULES, FOUR_DAYS_LATE) == "no rule was cited"


def test_amount_from_a_rule_that_was_not_cited_is_rejected():
    reply = "You can get ₹25,000 [fraud-customer-negligence-2027]."
    assert find_problem_in_reply(reply, FRAUD_RULES, None) is not None
    reply = "You can get ₹25,000 [fraud-small-value-compensation-2027]."
    assert find_problem_in_reply(reply, FRAUD_RULES, None) is None


def test_amount_in_words_is_rejected():
    reply = "You will get nine hundred rupees [p2p-2026]."
    assert find_problem_in_reply(reply, RULES, FOUR_DAYS_LATE) == "an amount is written in words"


def test_30_days_is_accepted_when_the_cited_rule_says_it():
    reply = "Wait for a reply within 30 days [ombudsman-2026]."
    assert find_problem_in_reply(reply, [ALL_RULES["ombudsman-2026"]], None) is None


def test_time_limit_from_a_rule_that_was_not_cited_is_rejected():
    rules = [ALL_RULES["fraud-bank-fault-2027"], ALL_RULES["fraud-complaint-deadline-2027"]]
    reply = "The bank must reply within 45 calendar days [{}]."
    assert find_problem_in_reply(reply.format("fraud-bank-fault-2027"), rules, None) == NO_TIME_LIMIT
    assert find_problem_in_reply(reply.format("fraud-complaint-deadline-2027"), rules, None) is None


def test_days_late_must_match_the_calculation():
    assert find_problem_in_reply("The money is 4 days late [p2p-2026].", RULES, FOUR_DAYS_LATE) is None
    assert find_problem_in_reply("The money is 9 days late [p2p-2026].", RULES, FOUR_DAYS_LATE) == NO_TIME_LIMIT


def test_working_days_are_not_the_same_as_days():
    rules = [ALL_RULES["fraud-zero-liability-2025"]]
    reply = "Tell the bank within {} [fraud-zero-liability-2025]."
    assert find_problem_in_reply(reply.format("three working days"), rules, None) is None
    assert find_problem_in_reply(reply.format("3 days"), rules, None) == NO_TIME_LIMIT


def test_number_inside_a_rule_id_is_not_a_time_limit():
    rules = [ALL_RULES["fraud-refund-10-days-2025"]]
    reply = "The bank must refund within 10 working days [fraud-refund-10-days-2025]."
    assert find_problem_in_reply(reply, rules, None) is None


def test_wrong_percentage_is_rejected():
    reply = "You can get back {} of your net loss [fraud-small-value-compensation-2027]."
    for right in ("85%", "85 per cent", "eighty-five percent"):
        assert find_problem_in_reply(reply.format(right), FRAUD_RULES, None) is None
    for wrong in ("90%", "ninety per cent"):
        assert "percentage" in find_problem_in_reply(reply.format(wrong), FRAUD_RULES, None)


@pytest.mark.parametrize("day", [
    "29 December 2026", "December 29", "29/12/2026", "2026-12-29", "the 5th of January", "tomorrow",
])
def test_calendar_date_is_rejected(day):
    reply = f"The money must come back by {day} [p2p-2026]."
    assert find_problem_in_reply(reply, RULES, FOUR_DAYS_LATE) == "it gives a calendar date"


@pytest.mark.parametrize("text, limits", [
    ("within 30 days", {(30, "day")}),
    ("within 5 calendar days", {(5, "day")}),
    ("4 to 7 working days", {(4, "working day"), (7, "working day")}),
    ("four to seven bank working days", {(4, "working day"), (7, "working day")}),
    ("a 45-day limit", {(45, "day")}),
    ("9 (nine) days", {(9, "day")}),
    ("one year and 30 days", {(1, "year"), (30, "day")}),
    ("within 24 hours", {(24, "hour")}),
    ("within 48hrs", {(48, "hour")}),
    ("by day 30", {(30, "day")}),
    ("in a week", {(1, "week")}),
    ("T + 1 day", {(1, "day")}),
    ("₹100 per day", set()),
    ("₹400 for each day", set()),
])
def test_time_limits_are_read(text, limits):
    assert find_time_limits(text) == limits


@pytest.mark.parametrize("words", ["in a few days", "in a couple of weeks", "with half missing"])
def test_vague_numbers_are_rejected(words):
    reply = f"The money comes back {words} [p2p-2026]."
    assert "not given as a number" in find_problem_in_reply(reply, RULES, FOUR_DAYS_LATE)


def test_a_complete_good_reply_is_accepted():
    reply = (
        "You sent money by UPI, but your friend did not get it [p2p-2026]. "
        "The bank must return the money within 1 day after the payment [p2p-2026]. "
        "It is 4 days late. The possible compensation is ₹400, at ₹100 per day [p2p-2026]. "
        "Ask your bank who will receive it."
    )
    assert find_problem_in_reply(reply, RULES, FOUR_DAYS_LATE) is None


def test_percentages_are_read():
    assert find_percentages("85%, 10 per cent and twenty-five percent") == {85, 10, 25}


@pytest.mark.parametrize("sentence", [
    "You will get ₹400.",
    "The bank must pay you Rs. 400.",
    "The compensation goes to the beneficiary.",
    "The penalty is for the person you paid.",
    "Your compensation is ₹400.",
    "Compensation is due to whoever sent the money.",
    "₹400 is credited to the customer's account.",
    "The possible amount is ₹400. Your friend will receive it.",
    "The possible amount is ₹400. It goes to your friend.",
])
def test_naming_who_gets_the_money_is_found(sentence):
    assert says_who_gets_compensation(sentence)


@pytest.mark.parametrize("sentence", [
    "Possible compensation is ₹400.",
    "Your friend did not receive the money. The compensation is ₹100 for each day of delay.",
    "The bank must pay this by itself, without waiting for a complaint.",
    "RBI does not make clear who receives the compensation in a person-to-person transfer.",
    "Ask your bank who will receive the ₹400.",
    "The money left your account.",
])
def test_neutral_sentences_are_allowed(sentence):
    assert not says_who_gets_compensation(sentence)


def test_who_gets_it_is_only_checked_for_payments_to_a_person():
    reply = "You can get ₹200 [p2m-2026]."
    assert find_problem_in_reply(reply, [ALL_RULES["p2m-2026"]], TWO_DAYS_LATE) is None


def test_every_rule_summary_passes_its_own_number_checks():
    for rule in ALL_RULES.values():
        reply = f"{rule['summary']} [{rule['id']}]"
        problem = find_problem_in_reply(reply, [rule], None)
        assert problem is None, f"{rule['id']}: {problem}"


def test_known_limit_correct_numbers_with_a_wrong_meaning_pass():
    """This reply is wrong, but the checks cannot see it. Sharing an OTP is carelessness, and the
    cited rule is for failures outside the user's control. The id and the 5 days are both real.
    """
    rule = ALL_RULES["fraud-third-party-breach-2027"]
    reply = (
        "You shared your OTP, but you lose nothing if you report it within 5 calendar days "
        "[fraud-third-party-breach-2027]."
    )
    assert find_problem_in_reply(reply, [rule], None) is None
