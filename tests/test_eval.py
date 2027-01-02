"""Tests for the evaluation script's own arithmetic."""

from pathlib import Path

import pytest

from eval.run_eval import check_questions, evaluate, load_questions, percentile_95, recall_at
from search import load_chunks

PROJECT = Path(__file__).parent.parent
CHUNKS = load_chunks(PROJECT / "chunks.jsonl")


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
