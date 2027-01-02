"""Read the amount, date and UPI reference from a bank SMS, and hide private details.

Nothing here saves, prints or logs the SMS.
"""

import re
from datetime import date

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

# "Rs 500", "INR 500", "₹500", or SBI's style: "debited by 500.0"
AMOUNT = re.compile(
    r"(?:\brs\.?|\binr\.?|₹|\bdebited (?:by|for|with))\s*(\d[\d,]*(?:\.\d{1,2})?)", re.I
)
BALANCE_WORD = re.compile(r"\b(?:bal|balance|limit|lmt)\b[\s:.\-a-z]*$", re.I)

NUMBER_DATE = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?!\d)")
WORD_DATE = re.compile(
    r"(?<!\d)(\d{1,2})[\s-]?(" + "|".join(MONTHS) + r")[a-z]*[\s,-]*(\d{4}|\d{2})(?!\d)", re.I
)

LABELLED_REFERENCE = re.compile(
    r"\b(?:refno|ref|reference|rrn|utr)\b(?:\s*(?:id|no|number)\b)*[\s.:/#-]*(\d{12})(?!\d)", re.I
)
ANY_12_DIGITS = re.compile(r"(?<![\d+])(\d{12})(?!\d)")
INDIAN_PHONE = re.compile(r"91[6-9]\d{9}")

MONEY_OUT = r"debit(?:ed)?|sent|paid|spent|withdrawn|transferred"
MONEY_IN = r"credited|credit(?!\s+card)|received|deposited"
MONEY_DIRECTION = re.compile(rf"\b(?:({MONEY_OUT})|({MONEY_IN}))\b", re.I)
# "will be reversed" is a promise in a payment SMS. The money has not come back yet.
MONEY_BACK = re.compile(
    r"(?<!will be )(?<!will be auto-)(?<!shall be )\b(?:refund(?:ed)?|reversed|reversal|returned)\b", re.I
)
NOT_A_PAYMENT = (
    "This SMS is about money coming into your account, not about your payment. "
    "Paste the SMS about the payment, or fill in the payment date yourself."
)


def find_amount(sms):
    """Return the first rupee amount that is not an account balance, or None."""
    for match in AMOUNT.finditer(sms):
        text_before = sms[max(0, match.start() - 25):match.start()]
        if not BALANCE_WORD.search(text_before):
            return float(match.group(1).replace(",", ""))
    return None


def make_date(day, month, year):
    """Return a date, or None if it is not a real one. A year like 27 means 2027."""
    year = int(year)
    if year < 100:
        year += 2000
    try:
        return date(year, int(month), int(day))
    except ValueError:
        return None


def find_date(sms):
    """Return the first real date, reading the day first: 05-01-27 is 5 January 2027."""
    found = []
    for match in NUMBER_DATE.finditer(sms):
        found.append((match.start(), make_date(*match.groups())))
    for match in WORD_DATE.finditer(sms):
        day, month_name, year = match.groups()
        month = MONTHS.index(month_name.lower()) + 1
        found.append((match.start(), make_date(day, month, year)))

    real_dates = [(position, day) for position, day in found if day is not None]
    return min(real_dates)[1] if real_dates else None


def find_reference(sms):
    """Return the 12-digit UPI reference, or None.

    A phone number with 91 in front also has 12 digits. So a number with a word like
    "Ref" before it is best, and a number that looks like a phone is skipped.
    """
    labelled = LABELLED_REFERENCE.search(sms)
    if labelled:
        return labelled.group(1)
    for match in ANY_12_DIGITS.finditer(sms):
        if not INDIAN_PHONE.fullmatch(match.group(1)):
            return match.group(1)
    return None


def is_money_coming_in(sms):
    """Return True for a refund, a reversal or a credit to the user's account.

    The first word decides. "Debited... RAMESH credited" is a payment, because the user's
    account comes first and was debited.
    """
    if MONEY_BACK.search(sms):
        return True
    first = MONEY_DIRECTION.search(sms)
    return first is not None and first.group(2) is not None


def read_sms(sms):
    """Return the amount, date and reference found in the SMS. Missing ones are None.

    If money came in, nothing is filled in, and a message says why.
    """
    if is_money_coming_in(sms):
        return {"amount": None, "paid_on": None, "reference": None, "message": NOT_A_PAYMENT}
    return {
        "amount": find_amount(sms),
        "paid_on": find_date(sms),
        "reference": find_reference(sms),
    }


# Order matters: a UPI ID can contain a phone number, so UPI IDs are hidden first.
PRIVATE_DETAILS = [
    (re.compile(r"[\w.\-]+@[\w.\-]+"), "[UPI_ID]"),
    (re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"), "[PHONE]"),
    (
        re.compile(
            r"(\b(?:a/c|ac|acct?|account)\b\.?(?:\s*(?:no|number|ending|in|with|is)\b\.?)*[\s:]*)"
            r"[x*]*\d{3,18}\b",
            re.I,
        ),
        r"\1[ACCOUNT]",
    ),
    (re.compile(r"[x*]{2,}\d{3,}", re.I), "[ACCOUNT]"),
    (re.compile(r"(?<!\d)\d{4}(?:[ -]\d{4}){2,3}(?!\d)"), "[NUMBER]"),
    (re.compile(r"(?<!\d)\d{9,}(?!\d)"), "[NUMBER]"),
]


def mask_private_details(text):
    """Hide UPI IDs, phone numbers, account numbers and other long numbers."""
    for pattern, label in PRIVATE_DETAILS:
        text = pattern.sub(label, text)
    return text
