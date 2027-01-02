"""Tests for the questions asked by the command-line app."""

from datetime import date

import ask

TODAY = date(2027, 1, 2)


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
    ask.print_amount("P2P_NOT_CREDITED", date(2026, 12, 28), None, TODAY)
    output = capsys.readouterr().out
    assert "POSSIBLE COMPENSATION" in output
    assert "Rs.400" in output
    assert "4.4(a)" in output and "4.8" in output


def test_shop_amount_has_no_beneficiary_note(capsys):
    ask.print_amount("P2M_NOT_CONFIRMED", date(2026, 12, 20), None, TODAY)
    output = capsys.readouterr().out
    assert "Rs.800" in output
    assert "beneficiary" not in output
