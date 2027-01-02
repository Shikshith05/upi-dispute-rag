"""Ask about a UPI problem, then print the RBI rules, scores, amount and source."""

import sys
from datetime import date
from pathlib import Path

from calculate import DAYS_ALLOWED, compensation, compensation_note
from search import MIN_SCORE, TOP_K, find_rules, load_chunks

CHUNKS_PATH = Path(__file__).parent / "chunks.jsonl"

PROBLEMS = {
    "P2P_NOT_CREDITED": "Sent to a person, but they did not get the money",
    "P2M_NOT_CONFIRMED": "Paid a shop, but the shop got no confirmation",
    "FRAUD": "Fraud, or a payment I did not approve",
    "BANK_NOT_RESPONDING": "The bank is not solving my complaint",
}
BANK_TYPES = {
    "COMMERCIAL": "Commercial bank (SBI, HDFC, ICICI...)",
    "SMALL_FINANCE": "Small finance bank",
    "PAYMENTS": "Payments bank",
    "LOCAL_AREA": "Local area bank",
    "RRB": "Regional rural bank",
    "UCB": "Urban co-operative bank",
    "RCB": "Rural co-operative bank",
}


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


def print_rule(chunk, score):
    """Print one rule with its score, dates and source."""
    print(f"\n[{chunk['id']}] score {score:.2f}")
    print(f"  In simple words: {chunk['summary']}")
    print(f"  Official text: {chunk['text']}")
    print(f"  Active: {chunk['start']} to {chunk['end'] or 'now'}")
    print(f"  Source: {chunk['source']}")
    print(f"  Link: {chunk['url']}")


def print_results(results):
    """Print the best matches first, then the other rules that also applied."""
    best_score = results[0][1]
    if best_score < MIN_SCORE:
        print("\nWarning: weak match. Check that these rules fit your question.")

    print("\n=== BEST MATCHES ===")
    for chunk, score in results[:TOP_K]:
        print_rule(chunk, score)

    if len(results) > TOP_K:
        print("\n=== OTHER RULES THAT ALSO APPLIED ===")
        for chunk, score in results[TOP_K:]:
            print_rule(chunk, score)


def print_amount(problem, paid_on, returned_on, today):
    """Print the compensation, if this problem has a fixed daily amount."""
    print("\n=== POSSIBLE COMPENSATION ===")
    if problem not in DAYS_ALLOWED:
        print("No fixed daily compensation for this problem. Read the rules above.")
        return
    try:
        amount = compensation(problem, paid_on, returned_on, today)
    except ValueError as error:
        print(f"Could not calculate: {error}")
        return
    print(f"Rs.{amount}")
    if returned_on is None:
        print("Counted up to today, because the money is not back yet.")
    note = compensation_note(problem)
    if amount > 0 and note:
        print(note)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # so the rupee sign always prints
    today = date.today()
    print("UPI Problem Helper")

    problem = ask_choice("What went wrong?", PROBLEMS)
    bank_type = ask_choice("What type of bank is it?", BANK_TYPES)
    paid_on = ask_date("\nPayment date", today)

    returned_on = None
    if problem in DAYS_ALLOWED:
        returned_on = ask_date("Date the money came back, or Enter if not yet", today, optional=True)

    complained_on = None
    if problem == "BANK_NOT_RESPONDING":
        complained_on = ask_ombudsman_date(today)

    question = input("Describe the problem in your own words: ").strip()

    print("\nSearching...")
    chunks = load_chunks(CHUNKS_PATH)
    results = find_rules(chunks, question, problem, bank_type, paid_on, complained_on)
    if not results:
        print("No RBI rule in our data matches this problem, bank type and date.")
        return

    print_results(results)
    print_amount(problem, paid_on, returned_on, today)


if __name__ == "__main__":
    main()
