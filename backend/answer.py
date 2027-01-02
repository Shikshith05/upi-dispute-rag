"""Put the whole answer together: rules, amount, explanation, next steps and complaint."""

from calculate import (
    compensation,
    compensation_note,
    count_late_days,
    find_daily_rule,
    get_due_date,
)
from explain import explain
from messages import NEXT_STEPS, find_notices, write_complaint
from options import PROBLEMS
from search import find_rules, is_weak_match

RULE_FIELDS = ("id", "summary", "text", "start", "end", "source", "url")


def find_date_error(paid_on, returned_on, complained_on, today):
    """Return a message if the dates cannot be right, or None."""
    if paid_on > today:
        return "The payment date cannot be in the future."
    if returned_on and returned_on > today:
        return "The return date cannot be in the future."
    if returned_on and returned_on < paid_on:
        return "The return date cannot be before the payment date."
    if complained_on and complained_on > today:
        return "The Ombudsman complaint date cannot be in the future."
    if complained_on and complained_on < paid_on:
        return "The Ombudsman complaint date cannot be before the payment date."
    return None


def show_rule(rule):
    """Return only the parts of a rule that the user needs."""
    return {field: rule[field] for field in RULE_FIELDS}


def work_out_compensation(rule, paid_on, returned_on, today):
    """Return the possible amount, and how we got it, from a rule with a daily amount."""
    late_days = count_late_days(rule, paid_on, returned_on, today)
    return {
        "amount": compensation(rule, late_days),
        "late_days": late_days,
        "rupees_per_day": rule["rupees_per_day"],
        "due_date": get_due_date(rule, paid_on),
        "counted_to": returned_on or today,
        "still_counting": returned_on is None,
        "note": compensation_note(rule),
    }


def build_answer(chunks, problem, bank_type, paid_on, today, returned_on=None,
                 complained_on=None, question="", amount=None, reference=None):
    """Run every step for one problem and return the answer as a dictionary."""
    question = question.strip() or PROBLEMS[problem]
    if problem == "BANK_NOT_RESPONDING" and complained_on is None:
        complained_on = today  # not complained to the Ombudsman yet, so today's rule applies

    results = find_rules(chunks, question, problem, bank_type, paid_on, complained_on)
    rules = [rule for rule, _ in results]

    # The daily amount comes from a rule, so without such a rule there is no amount.
    daily_rule = find_daily_rule(rules)
    money = work_out_compensation(daily_rule, paid_on, returned_on, today) if daily_rule else None

    explanation, status = None, "no_rule_fits"
    if rules:
        explanation, status = explain(question, rules, money)

    return {
        "rules": [{**show_rule(rule), "score": score} for rule, score in results],
        "weak_match": bool(results) and is_weak_match(results),
        "notices": find_notices(problem, bank_type, paid_on) if rules else [],
        "compensation": money,
        "explanation": explanation,
        "explanation_status": status,
        "next_steps": NEXT_STEPS[problem],
        "complaint": write_complaint(problem, paid_on, returned_on, amount, reference, money),
    }
