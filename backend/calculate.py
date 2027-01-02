"""Work out the compensation for a failed UPI payment that was returned late.

The allowed days and the daily amount come from the rule, so a new rule needs no new code.
"""

from datetime import timedelta


def find_daily_rule(rules):
    """Return the first rule that has a daily amount, or None."""
    return next((rule for rule in rules if "rupees_per_day" in rule), None)


def get_due_date(rule, paid_on):
    """Return the last day the money can come back without being late."""
    return paid_on + timedelta(days=rule["days_allowed"])


def count_late_days(rule, paid_on, returned_on, today):
    """Return how many days late the money is. Use returned_on=None if not returned yet."""
    if "days_allowed" not in rule:
        raise ValueError(f"No daily compensation rule for problem: {rule['problem']}")

    if returned_on is None:
        if today < paid_on:
            raise ValueError("The payment date cannot be in the future.")
        last_day = today
    else:
        if returned_on < paid_on:
            raise ValueError("The return date cannot be before the payment date.")
        last_day = returned_on

    return max(0, (last_day - get_due_date(rule, paid_on)).days)


def compensation(rule, late_days):
    """Return the compensation in rupees."""
    return late_days * rule["rupees_per_day"]


def compensation_note(rule):
    """Return a warning about who receives the money, or an empty string.

    The paragraph numbers come from the rule that was used, because each RBI document has its own.
    """
    if rule["problem"] != "P2P_NOT_CREDITED":
        return ""
    beneficiary_para = f" ({rule['beneficiary_para']})" if "beneficiary_para" in rule else ""
    customer_para = f" ({rule['customer_para']})" if "customer_para" in rule else ""
    return (
        "RBI's rules do not make clear who receives this money when you pay a person. "
        f"One part{beneficiary_para} says the penalty goes to the beneficiary, the person you paid. "
        f"Another part{customer_para} says it goes to the customer's account. "
        "Ask your bank who will get it."
    )


def describe_calculation(money):
    """Say in words what the code calculated. The reply may use these numbers."""
    if money is None:
        return "No amount was calculated."
    return (
        f"Possible compensation: ₹{money['amount']} "
        f"({money['late_days']} days late, ₹{money['rupees_per_day']} per day)."
    )
