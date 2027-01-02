"""Work out the compensation for a failed UPI payment that was returned late."""

from datetime import timedelta

RUPEES_PER_DAY = 100
DAYS_ALLOWED = {
    "P2P_NOT_CREDITED": 1,
    "P2M_NOT_CONFIRMED": 5,
}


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

    due_date = paid_on + timedelta(days=DAYS_ALLOWED[problem])
    late_days = (last_day - due_date).days
    return max(0, late_days) * RUPEES_PER_DAY
