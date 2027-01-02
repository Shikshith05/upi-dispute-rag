"""Fixed texts: the next steps, notices and the complaint letter. No LLM writes these."""

from datetime import date

NEXT_STEPS = {
    "P2P_NOT_CREDITED": [
        "Ask your friend to check their bank statement, not only the UPI app.",
        "Open the payment in your UPI app and raise a dispute. Note the complaint number.",
        "Complain to your bank in writing. Give the payment date and the UPI reference.",
        "If the bank does not reply within 30 days, or its reply does not help, complain to the RBI Ombudsman at https://cms.rbi.org.in.",
    ],
    "P2M_NOT_CONFIRMED": [
        "Ask the shop to check its payment records, and keep its answer or bill.",
        "Open the payment in your UPI app and raise a dispute. Note the complaint number.",
        "If the money does not come back in time, complain to your bank in writing. Give the payment date and the UPI reference.",
        "If the bank does not reply within 30 days, or its reply does not help, complain to the RBI Ombudsman at https://cms.rbi.org.in.",
    ],
    "FRAUD": [
        "Call 1930 (National Cyber Crime Helpline) now.",
        "Call your bank now, using the number on your card or its official website. Ask it to stop more payments.",
        "Report the fraud at https://cybercrime.gov.in and keep the complaint number.",
        "Send the bank a written complaint. Keep every message and screenshot.",
    ],
    "BANK_NOT_RESPONDING": [
        "Find proof of your complaint to the bank, such as an email or a complaint number. The Ombudsman needs it.",
        "Check that 30 days have passed since the bank got your complaint, or that you have the bank's reply.",
        "Complain to the RBI Ombudsman at https://cms.rbi.org.in, within the time limit in the rule below.",
        "For help with the form, call RBI on 14448.",
    ],
}

# RBI notification 13543, para 4(15A), covers a payment the customer approved "under coercion
# or duress". It does not mention a customer who approved a payment because of a lie.
NEW_FRAUD_RULES_START = date(2027, 1, 1)
APPROVED_SCAM_NOTICE = (
    "If you approved the payment yourself because of a scam, RBI's rules do not clearly say "
    "you are covered. Report it anyway and ask your bank. "
    "If you were threatened or forced, RBI's definition of fraud includes this kind of payment. "
    "What you get back still depends on the rules below."
)
# The older fraud rules only speak of "unauthorised" transactions.
OLD_FRAUD_RULES_NOTICE = (
    "These rules are about payments you did not authorise. If you approved the payment yourself, "
    "they may not cover you. Report it anyway and ask your bank."
)
# From to_check in the two Ombudsman rules.
SMALL_UCB_NOTICE = (
    "Only urban co-operative banks with deposits of Rs.50 crore or more are covered by the "
    "RBI Ombudsman. Ask your bank if it is covered."
)


def find_notices(problem, bank_type, paid_on):
    """Return the limits of the rules that this user should know about."""
    notices = []
    if problem == "FRAUD":
        is_new = paid_on >= NEW_FRAUD_RULES_START
        notices.append(APPROVED_SCAM_NOTICE if is_new else OLD_FRAUD_RULES_NOTICE)
    if problem == "BANK_NOT_RESPONDING" and bank_type == "UCB":
        notices.append(SMALL_UCB_NOTICE)
    return notices


def format_date(day):
    """Return a date such as 5 January 2027."""
    return f"{day.day} {day:%B %Y}"


def describe_payment(paid_on, amount, reference):
    """Return the payment details. Missing ones become blanks for the user to fill in."""
    amount_text = f"₹{amount:,.2f}" if amount is not None else "[amount]"
    return (
        f"Payment date: {format_date(paid_on)}\n"
        f"Amount: {amount_text}\n"
        f"UPI reference: {reference or '[12-digit UPI reference]'}"
    )


def describe_late_payment(problem, returned_on, money):
    """Return what went wrong with a failed payment and what the user asks for."""
    receiver = "the person I paid" if problem == "P2P_NOT_CREDITED" else "the shop"
    lines = [f"My account was debited, but {receiver} did not receive this UPI payment."]
    if returned_on is None:
        lines.append("The money has not come back to my account. Please return it.")
    else:
        lines.append(f"The money came back only on {format_date(returned_on)}.")
    if money and money["late_days"] > 0:
        lines.append(ask_for_compensation(problem, money, still_late=returned_on is None))
    return " ".join(lines)


def ask_for_compensation(problem, money, still_late):
    """Ask for the daily compensation. RBI is not clear who gets it if a person was paid."""
    count = f"By my count, this is ₹{money['amount']}{' so far' if still_late else ''}."
    if problem == "P2P_NOT_CREDITED":
        return (
            "Please also pay any compensation due under RBI's rules, "
            f"and confirm who will receive it. {count}"
        )
    return (
        f"Please also pay the compensation of ₹{money['rupees_per_day']} per day of delay "
        f"under RBI's rules. {count}"
    )


def write_complaint(problem, paid_on, returned_on=None, amount=None, reference=None, money=None):
    """Return a complaint the user can copy, or None if there is nothing to complain about."""
    if returned_on is not None and not (money and money["late_days"]):
        return None

    receiver, subject = "The Manager\n[Bank name]", "Failed UPI payment"
    if problem == "FRAUD":
        subject = "Report of a fraudulent UPI payment"
        body = (
            "I am reporting this payment as fraud. Please stop further payments from my account, "
            "register this complaint, and send me the complaint number. "
            "Please check who is liable under RBI's rules and return the money that is due to me."
        )
    elif problem == "BANK_NOT_RESPONDING":
        receiver, subject = "The RBI Ombudsman", "Complaint against [bank name]"
        body = (
            "I complained to my bank about this payment on [date], complaint number [number]. "
            "The bank [did not reply within 30 days / gave a reply that does not solve the problem]. "
            "Please look into my complaint. Proof of my complaint to the bank is attached."
        )
    else:
        body = describe_late_payment(problem, returned_on, money)

    return (
        f"To: {receiver}\n\nSubject: {subject}\n\n{body}\n\n"
        f"{describe_payment(paid_on, amount, reference)}\n\n"
        f"Name: [your name]\nPhone: [your phone number]"
    )
