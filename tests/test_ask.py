"""Tests for the questions asked by the command-line app."""

from datetime import date

import ask
import search
from answer import work_out_compensation

TODAY = date(2027, 1, 2)
RULES = {rule["id"]: rule for rule in search.load_chunks(ask.CHUNKS_PATH)}


def type_answers(monkeypatch, answers):
    """Make input() return these answers, one by one."""
    answers = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))


def test_empty_ombudsman_date_means_today(monkeypatch):
    type_answers(monkeypatch, [""])
    assert ask.ask_ombudsman_date(TODAY) == TODAY


def test_given_ombudsman_date_is_used(monkeypatch):
    type_answers(monkeypatch, ["2026-07-05"])
    assert ask.ask_ombudsman_date(TODAY) == date(2026, 7, 5)


def test_future_date_is_asked_again(monkeypatch):
    type_answers(monkeypatch, ["2027-01-03", "2027-01-01"])
    assert ask.ask_ombudsman_date(TODAY) == date(2027, 1, 1)


def test_person_to_person_amount_says_who_gets_it_is_unclear(capsys):
    ask.print_amount(work_out_compensation(RULES["p2p-2026"], date(2026, 12, 28), None, TODAY))
    output = capsys.readouterr().out
    assert "POSSIBLE COMPENSATION" in output
    assert "Rs.400" in output
    assert "4.4(a)" in output and "4.8" in output


def test_shop_amount_has_no_beneficiary_note(capsys):
    ask.print_amount(work_out_compensation(RULES["p2m-2019"], date(2026, 12, 20), None, TODAY))
    output = capsys.readouterr().out
    assert "Rs.800" in output
    assert "beneficiary" not in output


def run_app(monkeypatch, capsys, answers):
    """Run the whole app with a fake model and return what it prints."""
    monkeypatch.setattr(search, "rank_by_meaning", lambda q, chunks: [(c, 0.5) for c in chunks])
    monkeypatch.setattr(ask.sys.stdout, "reconfigure", lambda **settings: None, raising=False)
    type_answers(monkeypatch, answers)
    ask.main()
    return capsys.readouterr().out


def test_whole_app_prints_the_rule_and_the_amount(monkeypatch, capsys):
    output = run_app(monkeypatch, capsys, ["1", "1", "2026-12-20", "2026-12-25", "no money"])
    assert "[p2p-2019] meaning score 0.50" in output
    assert "Rs.400" in output
    assert "EXPLANATION" not in output  # there is no LLM key


def test_whole_app_says_when_no_rule_matches(monkeypatch, capsys):
    output = run_app(monkeypatch, capsys, ["1", "1", "2015-01-01", "", "no money"])
    assert "No RBI rule in our data matches" in output
    assert "Rs." not in output


def test_whole_app_explains_wrong_dates(monkeypatch, capsys):
    output = run_app(monkeypatch, capsys, ["1", "1", "2026-12-20", "2026-12-19", "no money"])
    assert "return date cannot be before the payment date" in output


def test_whole_app_prints_the_approved_scam_notice(monkeypatch, capsys):
    output = run_app(monkeypatch, capsys, ["3", "1", "2027-01-01", "I was tricked"])
    assert "Please note: If you approved the payment yourself because of a scam" in output
