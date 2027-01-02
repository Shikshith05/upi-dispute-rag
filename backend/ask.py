"""Ask about a UPI problem, then print the RBI rules, scores, amount and source."""

import sys
from datetime import date
from pathlib import Path

from answer import build_answer, find_date_error
from options import BANK_TYPES, FAILED_PAYMENTS, PROBLEMS
from search import TOP_K, load_chunks

CHUNKS_PATH = Path(__file__).parent / "chunks.jsonl"


def ask_choice(title, options):
    """Show a numbered list and return the key of the option the user picks."""
    keys = list(options)
    print(f"\n{title}")
    for number, key in enumerate(keys, start=1):
        print(f"  {number}. {options[key]}")
    while True:
        answer = input("Type a number: ").strip()
        if answer.isdecimal() and 1 <= int(answer) <= len(keys):
            return keys[int(answer) - 1]
        print(f"Please type a number from 1 to {len(keys)}.")


def ask_date(prompt, today, optional=False):
    """Ask until the user types a real date that is not in the future."""
    while True:
        answer = input(f"{prompt} (YYYY-MM-DD): ").strip()
        if optional and answer == "":
            return None
        try:
            day = date.fromisoformat(answer)
        except ValueError:
            print("Please type a date like 2026-12-24.")
            continue
        if day <= today:
            return day
        print("The date cannot be in the future.")


def ask_ombudsman_date(today):
    """Ask when the user complained to the Ombudsman. Empty means not yet, so use today."""
    prompt = "Date you complained to the RBI Ombudsman, or Enter if not yet"
    return ask_date(prompt, today, optional=True) or today


def print_rule(rule):
    """Print one rule with its score, dates and source."""
    print(f"\n[{rule['id']}] meaning score {rule['score']:.2f}")
    print(f"  In simple words: {rule['summary']}")
    print(f"  Official text: {rule['text']}")
    print(f"  Active: {rule['start']} to {rule['end'] or 'now'}")
    print(f"  Source: {rule['source']}")
    print(f"  Link: {rule['url']}")


def print_rules(rules, weak_match):
    """Print the best matches first, then the other rules that also applied."""
    if weak_match:
        print("\nWarning: weak match. Check that these rules fit your question.")

    print("\n=== BEST MATCHES ===")
    for rule in rules[:TOP_K]:
        print_rule(rule)

    if len(rules) > TOP_K:
        print("\n=== OTHER RULES THAT ALSO APPLIED ===")
        for rule in rules[TOP_K:]:
            print_rule(rule)


def print_amount(money):
    """Print the compensation, if this problem has a fixed daily amount."""
    print("\n=== POSSIBLE COMPENSATION ===")
    if money is None:
        print("No fixed daily compensation for this problem. Read the rules above.")
        return
    print(f"Rs.{money['amount']}")
    if money["still_counting"]:
        print("Counted up to today, because the money is not back yet.")
    if money["amount"] > 0 and money["note"]:
        print(money["note"])


def print_answer(answer):
    """Print the rules, the amount and, if there is one, the LLM's explanation."""
    if not answer["rules"]:
        print("No RBI rule in our data matches this problem, bank type and date.")
        return
    print_rules(answer["rules"], answer["weak_match"])
    for notice in answer["notices"]:
        print(f"\nPlease note: {notice}")
    print_amount(answer["compensation"])
    if answer["explanation"]:
        print("\n=== EXPLANATION (written by AI, check the rules above) ===")
        print(answer["explanation"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # so the rupee sign always prints
    today = date.today()
    print("UPI Problem Helper")

    problem = ask_choice("What went wrong?", PROBLEMS)
    bank_type = ask_choice("What type of bank is it?", BANK_TYPES)
    paid_on = ask_date("\nPayment date", today)

    returned_on = None
    if problem in FAILED_PAYMENTS:
        returned_on = ask_date("Date the money came back, or Enter if not yet", today, optional=True)

    complained_on = None
    if problem == "BANK_NOT_RESPONDING":
        complained_on = ask_ombudsman_date(today)

    question = input("Describe the problem in your own words: ").strip()

    date_error = find_date_error(paid_on, returned_on, complained_on, today)
    if date_error:
        print(date_error)
        return

    print("\nSearching...")
    chunks = load_chunks(CHUNKS_PATH)
    print_answer(
        build_answer(
            chunks, problem, bank_type, paid_on, today, returned_on, complained_on, question
        )
    )


if __name__ == "__main__":
    main()
