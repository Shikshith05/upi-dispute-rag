# Interview notes

Each part is marked **MUST KNOW**, **GOOD TO KNOW** or **SKIP**. Learn the MUST KNOW parts first. There are 8.

---

# Stage 1: rules, dates and money

## 1. Date filter: MUST KNOW

**What it does.** RBI changes its rules. A payment in 2026 follows the 2026 rule, even if you ask in 2027. The filter keeps only rules for your problem, your bank type and your date. Search runs after that.

**Why this way.** A date is a fact, so plain code can check it exactly. An embedding cannot: "31 December 2026" and "1 January 2027" look almost the same to it. We could have put dates in the question and hoped the search noticed, or used a vector database with metadata filters. With 23 rules, a Python loop is enough.

**Example.** Fraud at a commercial bank:
- Paid on 2026-12-31: 4 rules, all ending in `-2025`. You had 3 *working* days to report.
- Paid on 2027-01-01: 5 rules, all ending in `-2027`. You have 5 *calendar* days to report.

One day changes the whole answer.

**The code that matters** (`search.py`):

```python
def is_valid_on(chunk, day):
    start = date.fromisoformat(chunk["start"])
    if day < start:
        return False
    if chunk["end"] is None:
        return True
    return day <= date.fromisoformat(chunk["end"])
```

- `date.fromisoformat(...)` turns the text "2027-01-01" into a real date, so `<` compares days and not letters.
- `if day < start` : the rule had not started yet.
- `if chunk["end"] is None` : the rule is still active, so there is no last day to check.
- `day <= ...` : the last day counts. With `<`, a payment on 2026-12-31 would match no fraud rule.

`filter_chunks` also picks *which* date to use. Most rules use the payment date. The Ombudsman rules use the day you complain to the Ombudsman (`date_basis`).

**What can go wrong.** If a date in the file is wrong, the answer is wrong and looks confident. If the user picks the wrong problem or bank type, the right rule is removed before search can find it. Some dates are our reading of RBI's words; see `to_check` in `chunks.jsonl`.

## 2. Compensation: MUST KNOW

**What it does.** Works out ₹100 for each day the money is late. A person-to-person payment is late after 1 day. A shop payment is late after 5 days.

**Why this way.** It is simple arithmetic, so code does it and gets the same answer every time. We could have asked the LLM, but LLMs make arithmetic mistakes and state them confidently. This is money, so the LLM never calculates.

**Example.** Paid a friend on 5 January 2027, money back on 10 January. It was due on 6 January, so it is 4 days late: 4 × ₹100 = **₹400**. The same dates for a shop give **₹0**, because the shop limit is 10 January.

**The code that matters** (`calculate.py`):

```python
due_date = paid_on + timedelta(days=DAYS_ALLOWED[problem])
late_days = (last_day - due_date).days
return max(0, late_days) * RUPEES_PER_DAY
```

- `DAYS_ALLOWED[problem]` is 1 or 5. RBI writes these as "T + 1" and "T + 5". T is the payment day.
- `timedelta` adds days correctly across the end of a month.
- `last_day` is the day the money came back, or today if it has not.
- `max(0, ...)` : money that came back early must not give a negative amount.

**What can go wrong.** RBI does not say clearly who receives the money when you pay a person. Para 4.4(a) says the beneficiary. Para 4.8 says the customer's account. So we say "Possible compensation" and show that note. The code also trusts the dates the user types.

## 3. Summaries for search: GOOD TO KNOW

**What it does.** Each rule has RBI's exact `text` and a `summary` in plain English. Search uses the summary. The user can read both.

**Why this way.** People write "my friend didn't get it". RBI writes "beneficiary account is not credited". The model found these only weakly similar. We could have used a bigger model, or asked an LLM to rewrite each question, but both cost more on every question. Writing 23 summaries costs something once.

**Example.** "I sent money to my friend but they did not receive it" scored **0.245** with the official text and **0.519** with the summary.

**The code that matters** is one field name: the search embeds `chunk["summary"]` instead of `chunk["text"]`.

**What can go wrong.** A summary can leave out a detail or be wrong, and the LLM reads it too. That is why the official text and link are always shown. The summaries were written by an AI and checked against the RBI pages, but not by a lawyer.

---

# Stage 2: SMS reading

## 4. Reading the SMS: GOOD TO KNOW

**What it does.** Finds the amount, the payment date and the 12-digit UPI reference in a bank SMS, to save typing.

**Why this way.** Regular expressions are fast, free and easy to test, and the SMS stays private. An LLM could read unusual messages better, but we would have to send it private data.

**Example.** `Sent Rs.1,250.50 From HDFC Bank A/C *5678 To RAVI On 05/01/27 Ref 700587654321` gives 1250.50, 5 January 2027 and `700587654321`.

**The code that matters** (`sms.py`):

```python
def find_reference(sms):
    labelled = LABELLED_REFERENCE.search(sms)
    if labelled:
        return labelled.group(1)
    for match in ANY_12_DIGITS.finditer(sms):
        if not INDIAN_PHONE.fullmatch(match.group(1)):
            return match.group(1)
    return None
```

- `LABELLED_REFERENCE` looks for a word like "Ref" and then 12 digits. That is the strongest sign, so we try it first.
- `ANY_12_DIGITS` is the second try: 12 digits with no more digits beside them.
- `INDIAN_PHONE` is 91 and then a mobile number. `919876543210` also has 12 digits, so we skip it.
- `return None` : if we are not sure, we say nothing and the user types it.

**What can go wrong.** A bank may use a new message style, and we find nothing. An unlabelled reference that starts with 91 and then 6 to 9 is skipped. We tested with made-up messages, not real ones.

## 5. Hiding private details: GOOD TO KNOW

**What it does.** Replaces account numbers, phone numbers and UPI IDs with labels like `[PHONE]` before text goes to the LLM.

**Why this way.** The LLM belongs to another company. It does not need these details to explain a rule. We could have used a tool such as Microsoft Presidio, which finds more kinds of data but is a large dependency.

**Example.** `I sent it to 9876543210@ybl` becomes `I sent it to [UPI_ID]`.

**The code that matters** is a list of (pattern, label) pairs, used in order:

```python
for pattern, label in PRIVATE_DETAILS:
    text = pattern.sub(label, text)
return text
```

- The UPI ID pattern comes first. `9876543210@ybl` contains a phone number, so hiding phones first would leave `[PHONE]@ybl`.
- `pattern.sub(label, text)` replaces every match.

**What can go wrong.** Names and addresses are not hidden. An account number written in words is not found.
