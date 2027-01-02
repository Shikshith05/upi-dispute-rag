"""Tests for the evaluation script's own arithmetic."""

from pathlib import Path

import pytest

import search
from eval import run_eval
from eval.run_eval import (
    METHODS,
    check_questions,
    evaluate,
    keep_all_filters,
    keep_problem_and_bank,
    load_questions,
    percentile_95,
    recall_at,
)
from search import load_chunks

PROJECT = Path(__file__).parent.parent
CHUNKS = load_chunks(PROJECT / "backend" / "chunks.jsonl")
OTP_QUESTION = {
    "question": "I told a caller my OTP",
    "problem": "FRAUD",
    "bank_type": "COMMERCIAL",
    "paid_on": "2027-01-01",
    "complained_on": None,
}


@pytest.fixture
def fake_meaning(monkeypatch):
    """Replace the model with a ranking that keeps the order of the file."""
    def keep_order(question, chunks):
        return [(chunk, 0.5) for chunk in chunks]

    monkeypatch.setattr(search, "rank_by_meaning", keep_order)
    monkeypatch.setattr(run_eval, "rank_by_meaning", keep_order)


def found_ids(method, question):
    return {chunk["id"] for chunk, _ in METHODS[method](question, CHUNKS)}


def test_recall():
    assert recall_at(1, ["a", "b", "c"], ["b"]) == 0
    assert recall_at(3, ["a", "b", "c"], ["b"]) == 1
    assert recall_at(3, ["a", "b", "c"], ["b", "z"]) == 0.5
    assert recall_at(3, [], ["b"]) == 0


def test_percentile_95():
    assert percentile_95(list(range(1, 101))) == 95
    assert percentile_95([7]) == 7


def test_evaluate_counts_an_old_rule_as_wrong():
    questions = [
        {"expected_ids": ["new"], "is_date_question": True},
        {"expected_ids": ["old"], "is_date_question": False},
    ]
    scores = evaluate(lambda question, chunks: [({"id": "old"}, 1), ({"id": "new"}, 0)], questions, [])
    assert scores["recall_1"] == 0.5
    assert scores["recall_3"] == 1
    assert scores["dates_correct"] == 0


def test_dev_questions_are_labelled_and_have_real_ids():
    questions = load_questions(PROJECT / "eval" / "dev_questions.jsonl")
    assert len(questions) == 10
    check_questions(questions, CHUNKS)
    for question in questions:
        assert question["label"] == "AI-written, for checking the script only"


def test_unknown_expected_id_gives_error():
    with pytest.raises(ValueError, match="expected_ids"):
        check_questions([{"question": "x", "expected_ids": ["no-such-rule"]}], CHUNKS)


def test_comment_lines_are_skipped(tmp_path):
    path = tmp_path / "questions.jsonl"
    path.write_text('# a comment\n\n{"question": "x"}\n', encoding="utf-8")
    assert load_questions(path) == [{"question": "x"}]


def test_all_seven_methods_are_compared():
    assert list(METHODS) == [
        "keyword only",
        "meaning only",
        "hybrid",
        "keyword + filters",
        "meaning + filters",
        "hybrid + problem and bank filters, no date",
        "hybrid + filters",
    ]


def test_date_filter_is_the_only_difference_between_the_two_filters():
    with_date = {chunk["id"] for chunk in keep_all_filters(OTP_QUESTION, CHUNKS)}
    no_date = {chunk["id"] for chunk in keep_problem_and_bank(OTP_QUESTION, CHUNKS)}
    assert with_date < no_date
    assert "fraud-customer-negligence-2025" in no_date - with_date
    assert not any(rule_id.endswith("coop") for rule_id in no_date)  # wrong bank type
    assert all(rule_id.startswith("fraud") for rule_id in no_date)


def test_filtered_methods_search_the_same_rules_as_the_app(fake_meaning):
    app_ids = found_ids("hybrid + filters", OTP_QUESTION)
    assert len(app_ids) == 5
    assert found_ids("meaning + filters", OTP_QUESTION) == app_ids
    assert found_ids("keyword + filters", OTP_QUESTION) <= app_ids


def test_no_date_method_also_finds_old_rules(fake_meaning):
    ids = found_ids("hybrid + problem and bank filters, no date", OTP_QUESTION)
    assert "fraud-customer-negligence-2017" in ids
    assert "p2p-2026" not in ids


def test_methods_work_when_no_rule_passes_the_filters(fake_meaning):
    old = {**OTP_QUESTION, "paid_on": "2010-01-01"}
    for method in ("keyword + filters", "meaning + filters", "hybrid + filters"):
        assert found_ids(method, old) == set()
