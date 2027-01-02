"""Compare four ways to search: keyword, meaning, hybrid, and hybrid with filters.

Run: python eval/run_eval.py [questions file]
"""

import json
import math
import sys
import time
from datetime import date
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from search import find_rules, load_chunks, rank_by_keywords, rank_by_meaning, rank_hybrid

QUESTIONS_PATH = PROJECT / "eval" / "questions.jsonl"
TIMES_PER_QUESTION = 20  # each search is timed this many times


def load_questions(path):
    """Read one question per line. Empty lines and lines starting with # are skipped."""
    questions = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            questions.append(json.loads(line))
    return questions


def check_questions(questions, chunks):
    """Stop with a clear error if an expected rule id does not exist."""
    known_ids = {chunk["id"] for chunk in chunks}
    for question in questions:
        unknown = set(question["expected_ids"]) - known_ids
        if unknown or not question["expected_ids"]:
            raise ValueError(f"Wrong expected_ids in question: {question['question']}")


def search_with_filters(question, chunks):
    """Run the same search as the app."""
    complained_on = question["complained_on"]
    return find_rules(
        chunks,
        question["question"],
        question["problem"],
        question["bank_type"],
        date.fromisoformat(question["paid_on"]),
        date.fromisoformat(complained_on) if complained_on else None,
    )


METHODS = {
    "keyword only": lambda q, chunks: rank_by_keywords(q["question"], chunks, chunks),
    "meaning only": lambda q, chunks: rank_by_meaning(q["question"], chunks),
    "hybrid": lambda q, chunks: rank_hybrid(q["question"], chunks, chunks),
    "hybrid + filters": search_with_filters,
}


def recall_at(k, found_ids, expected_ids):
    """Return the share of expected rules that are in the first k results."""
    return len(set(found_ids[:k]) & set(expected_ids)) / len(expected_ids)


def average(values):
    """Return the average, or None for an empty list."""
    return sum(values) / len(values) if values else None


def percentile_95(values):
    """Return the value that 95% of the values are less than or equal to."""
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def time_search(search, question, chunks):
    """Return the time of each repeated search, in milliseconds."""
    times = []
    for _ in range(TIMES_PER_QUESTION):
        start = time.perf_counter()
        search(question, chunks)
        times.append((time.perf_counter() - start) * 1000)
    return times


def evaluate(search, questions, chunks):
    """Run one search method on every question and return its scores."""
    recall_1, recall_3, dates_correct, times = [], [], [], []
    for question in questions:
        found_ids = [chunk["id"] for chunk, _ in search(question, chunks)]
        expected_ids = question["expected_ids"]
        recall_1.append(recall_at(1, found_ids, expected_ids))
        recall_3.append(recall_at(3, found_ids, expected_ids))
        if question["is_date_question"]:
            dates_correct.append(float(found_ids[:1] != [] and found_ids[0] in expected_ids))
        times.extend(time_search(search, question, chunks))
    return {
        "recall_1": average(recall_1),
        "recall_3": average(recall_3),
        "dates_correct": average(dates_correct),
        "p95_ms": percentile_95(times),
    }


def as_percent(value):
    """Return 0.5 as "50%", and None as "-"."""
    return "-" if value is None else f"{value:.0%}"


def print_table(results):
    """Print one line for each search method."""
    print(f"{'Method':<18}{'Recall@1':>10}{'Recall@3':>10}{'Dates correct':>15}{'p95 time':>12}")
    for name, scores in results.items():
        print(
            f"{name:<18}{as_percent(scores['recall_1']):>10}{as_percent(scores['recall_3']):>10}"
            f"{as_percent(scores['dates_correct']):>15}{scores['p95_ms']:>9.1f} ms"
        )


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else QUESTIONS_PATH
    questions = load_questions(path)
    if not questions:
        print(f"{path.name} has no questions yet. See eval/README.md for how to write them.")
        return

    chunks = load_chunks(PROJECT / "chunks.jsonl")
    check_questions(questions, chunks)
    date_count = sum(question["is_date_question"] for question in questions)
    print(f"{path.name}: {len(questions)} questions, {date_count} of them about dates")
    for label in sorted({question["label"] for question in questions if "label" in question}):
        print(f"NOTE: {label}. Do not report these numbers as results.")

    rank_by_meaning("warm up", chunks)  # load the model and embed the rules before timing
    print_table({name: evaluate(search, questions, chunks) for name, search in METHODS.items()})


if __name__ == "__main__":
    main()
