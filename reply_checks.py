"""Check an LLM reply: rule ids, amounts, percentages, time limits and who gets the money."""

import re

from calculate import describe_calculation


def find_cited_ids(reply):
    """Return everything in square brackets, plus rule ids written without them."""
    in_brackets = re.findall(r"\[([^\]]*)\]", reply)
    ids = {part.strip() for group in in_brackets for part in group.split(",")}
    ids.update(re.findall(r"\b(?:p2p|p2m|fraud|ombudsman)-[a-z0-9-]*\d{4}(?:-coop)?\b", reply))
    return ids


NUMBER = r"(\d[\d,]*(?:\.\d+)?)"
UNIT = r"(?:\s*(lakh|crore)s?\b)?"
RUPEES_BEFORE = re.compile(r"(?:₹|\brs\b\.?|\binr\b\.?|\brupees?\b)\s*" + NUMBER + UNIT, re.I)
RUPEES_AFTER = re.compile(
    r"(?<![\d.,])" + NUMBER + UNIT + r"\s*(?:₹|/-|rs\b|inr\b|rupees?\b)", re.I
)
UNIT_VALUES = {"": 1, "lakh": 100_000, "crore": 10_000_000}


def find_amounts(text):
    """Return every rupee amount in the text as a set of numbers."""
    amounts = set()
    for pattern in (RUPEES_BEFORE, RUPEES_AFTER):
        for number, unit in pattern.findall(text):
            amounts.add(float(number.replace(",", "")) * UNIT_VALUES[unit.lower()])
    return amounts


MONEY_IN_WORDS = re.compile(r"\b(?:hundred|thousand|lakhs?|crores?)\b", re.I)
NUMBER_THEN_UNIT = re.compile(r"\d\s*(?:lakh|crore)s?\b", re.I)


ONES = "one two three four five six seven eight nine".split()
TEENS = (
    "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
)
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
WORD_VALUES = {word: value for value, word in enumerate(ONES + TEENS, start=1)}
WORD_VALUES |= {word: value * 10 for value, word in enumerate(TENS, start=2)}
NUMBER_WORDS = re.compile(
    rf"\b(?:({'|'.join(TENS)})(?:[\s-]({'|'.join(ONES)}))?|({'|'.join(ONES + TEENS)}))\b", re.I
)


def use_digits(text):
    """Change number words below 100 into digits: "forty-five days" -> "45 days"."""
    def add_up(match):
        return str(sum(WORD_VALUES[word.lower()] for word in match.groups() if word))

    text = NUMBER_WORDS.sub(add_up, text)
    return re.sub(r"\b(?:a|an)\s+(?=(?:hour|week|fortnight|month|year)\b)", "1 ", text, flags=re.I)


# "30 days", "4 to 7 working days", "45-day", "5th day", "1 year"
TIME_LIMIT = re.compile(
    r"(?<![\d.,₹])(?:(\d+(?:\.\d+)?)\s*(?:-|–|to|or|and)\s*)?(\d+(?:\.\d+)?)(?:st|nd|rd|th)?[\s)-]*"
    r"((?:(?:working|business|banking|bank|calendar|full|whole|more|extra|additional)\s+)*)"
    r"(minute|min|hour|hr|day|week|fortnight|month|year|yr)s?\b",
    re.I,
)
SHORT_UNITS = {"min": "minute", "hr": "hour", "yr": "year"}
DAY_NUMBER = re.compile(r"\bday\s+(\d+)", re.I)  # "by day 30"
# These cannot be compared with a number in a rule, so they are not accepted.
VAGUE_NUMBER = re.compile(
    r"\b(?:few|several|couple\s+of)\s+(?:minute|hour|day|week|month|year)s\b|\bhalf\b", re.I
)
PERCENTAGE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|per\s?cent\b|percentage\b|pct\b)", re.I)


def find_time_limits(text):
    """Return every time limit, like {(30, "day"), (3, "working day")}.

    Working days are kept apart from other days, because 3 working days can be 5 days.
    """
    text = use_digits(text)
    limits = {(float(number), "day") for number in DAY_NUMBER.findall(text)}
    for first, second, kind, unit in TIME_LIMIT.findall(text):
        unit = SHORT_UNITS.get(unit.lower(), unit.lower())
        if re.search(r"working|business|bank", kind, re.I):
            unit = "working " + unit
        limits.update((float(number), unit) for number in (first, second) if number)
    return limits


def find_percentages(text):
    """Return every percentage as a number: "85 per cent" -> {85.0}."""
    return {float(number) for number in PERCENTAGE.findall(use_digits(text))}


# The prompt has no calendar dates, so a date in the reply is always made up.
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
CALENDAR_DATE = re.compile(
    rf"(?<!\d)\d{{1,2}}(?:st|nd|rd|th)?(?:\s+of)?[\s-]+{MONTH}\b|\b{MONTH}\s+\d{{1,2}}(?!\d)"
    r"|(?<!\d)\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}(?!\d)|\b(?:[Tt]omorrow|[Tt]onight)\b"
)


PERSON_OR_ACCOUNT = re.compile(
    r"\b(?:you|your|yours|yourself|i|me|my|he|she|they|him|her|his|their|them|whoever|friends?|"
    r"beneficiary|beneficiaries|recipient|receiver|sender|remitter|originator|payer|payee|"
    r"customers?|users?|victim|family|brother|sister|mother|father|holder|accounts?|"
    r"(?<!-to-)person(?!-to-))\b",
    re.I,
)
ABOUT_COMPENSATION = re.compile(r"₹|\b(?:rs|inr|rupees?|compensat\w*|penalty|penalties)\b", re.I)
GETS_MONEY = re.compile(
    r"\b(?:will|shall|must|should|can|may|could|would|is|are)\s+(?:be\s+|also\s+)?"
    r"(?:receive|get|claim|pay|paid|credited|entitled|eligible|owed)\b"
    r"|\b(?:gets|receives|goes to|go to|belongs to)\b",
    re.I,
)


def says_who_gets_compensation(reply):
    """Return True if a sentence links the compensation, or getting money, to someone.

    This is strict on purpose. It rejects some harmless sentences, but RBI's rule is unclear,
    so a wrong promise is worse than a missing explanation.
    """
    text = re.sub(r"\b(rs)\.", r"\1", reply, flags=re.I)  # the dot in "Rs." ends no sentence
    text = re.sub(r"\byour bank\b", "the bank", text, flags=re.I)
    for sentence in re.split(r"[.!?]\s", text):
        about_money = ABOUT_COMPENSATION.search(sentence) or GETS_MONEY.search(sentence)
        if about_money and PERSON_OR_ACCOUNT.search(sentence):
            return True
    return False


def remove_ids(reply, ids):
    """Remove rule ids from the reply. Longer ids go first, because one can contain another."""
    for rule_id in sorted(ids, key=len, reverse=True):
        reply = reply.replace(rule_id, "")
    return reply


def get_allowed_text(cited_rules, amount):
    """Join everything the reply may take numbers from: the calculation and the cited rules."""
    parts = [describe_calculation(amount)]
    for rule in cited_rules:
        parts += [rule["summary"], rule["text"]]
    return " | ".join(parts)


def find_problem_in_reply(reply, rules, amount):
    """Return why the reply cannot be trusted, or None if it passes every check."""
    rules_by_id = {rule["id"]: rule for rule in rules}
    cited_ids = find_cited_ids(reply)
    if not cited_ids:
        return "no rule was cited"
    if not cited_ids <= set(rules_by_id):
        return "a cited rule was not retrieved"

    # Ids are removed first: "fraud-refund-10-days-2025" is a name, not a time limit.
    words = remove_ids(reply, cited_ids)
    allowed = get_allowed_text([rules_by_id[rule_id] for rule_id in cited_ids], amount)
    if not find_amounts(words) <= find_amounts(allowed):
        return "an amount is not in the calculation or a cited rule"
    if not find_percentages(words) <= find_percentages(allowed):
        return "a percentage is not in the calculation or a cited rule"
    if not find_time_limits(words) <= find_time_limits(allowed):
        return "a time limit is not in the calculation or a cited rule"
    if VAGUE_NUMBER.search(words):
        return "a time limit or share is not given as a number"
    if CALENDAR_DATE.search(words):
        return "it gives a calendar date"

    # "five hundred rupees" cannot be compared with a number, so it is not accepted.
    if MONEY_IN_WORDS.search(NUMBER_THEN_UNIT.sub("", reply)):
        return "an amount is written in words"
    if re.search(r"https?:|www\.|@|\d{9,}", reply):
        return "it contains a link, a UPI ID or a phone number"

    pays_a_person = any(rule["problem"] == "P2P_NOT_CREDITED" for rule in rules)
    if pays_a_person and says_who_gets_compensation(words):
        return "it says who receives the compensation"
    return None
