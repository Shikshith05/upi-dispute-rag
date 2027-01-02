"""Work out the compensation for a failed UPI payment that was returned late."""

from datetime import timedelta

RUPEES_PER_DAY = 100
DAYS_ALLOWED = {
    "P2P_NOT_CREDITED": 1,
    "P2M_NOT_CONFIRMED": 5,
}
PERSON_TO_PERSON_NOTE = (
    "RBI's rules do not make clear who receives this money when you pay a person. "
    "Paragraph 4.4(a) says the penalty goes to the beneficiary (the person you paid). "
    "Paragraph 4.8 says it goes to the customer's account. Ask your bank who will get it."
)


def get_due_date(problem, paid_on):
    """Return the last day the money can come back without being late."""
    return paid_on + timedelta(days=DAYS_ALLOWED[problem])


def compensation(problem, paid_on, returned_on, today):
    """Return the compensation in rupees. Use returned_on=None if not returned yet."""
    if problem not in DAYS_ALLOWED:
        raise ValueError(f"No daily compensation rule for problem: {problem}")

    if returned_on is None:
        if today < paid_on:
            raise ValueError("The payment date cannot be in the future.")
        last_day = today
    else:
        if returned_on < paid_on:
            raise ValueError("The return date cannot be before the payment date.")
        last_day = returned_on

    late_days = (last_day - get_due_date(problem, paid_on)).days
    return max(0, late_days) * RUPEES_PER_DAY


def compensation_note(problem):
    """Return a warning about who receives the money, or an empty string."""
    if problem == "P2P_NOT_CREDITED":
        return PERSON_TO_PERSON_NOTE
    return ""


def describe_calculation(amount):
    """Say in words what the code calculated. The reply may use these numbers."""
    if amount is None:
        return "No amount was calculated."
    late_days = amount // RUPEES_PER_DAY
    return f"Possible compensation: ₹{amount} ({late_days} days late, ₹{RUPEES_PER_DAY} per day)."
