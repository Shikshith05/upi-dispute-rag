"""Tests for the whole answer with a made-up later rule. The model is replaced with a fake one."""

from datetime import date
from pathlib import Path

import pytest

import search
from answer import build_answer

RULES = {rule["id"]: rule for rule in search.load_chunks(Path(__file__).parent.parent / "backend" / "chunks.jsonl")}

# This rule is not real. It pays Rs.200 per day, after 2 days, from 1 March 2027.
OLD_RULE = {**RULES["p2p-2026"], "end": "2027-02-28"}
LATER_RULE = {
    **RULES["p2p-2026"],
    "id": "p2p-made-up",
    "summary": "A made-up rule for this test. The compensation is ₹200 for each day of delay.",
    "start": "2027-03-01",
    "days_allowed": 2,
    "rupees_per_day": 200,
}


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    monkeypatch.setattr(search, "rank_by_meaning", lambda q, chunks: [(c, 0.5) for c in chunks])


def answer_for(paid_on, returned_on):
    return build_answer(
        [OLD_RULE, LATER_RULE], "P2P_NOT_CREDITED", "COMMERCIAL", paid_on,
        today=date(2027, 4, 1), returned_on=returned_on,
    )


@pytest.mark.parametrize("paid_on, returned_on, rule_id, late_days, amount", [
    # Paid on the last day of the old rule. The money came back when the new rule was active.
    (date(2027, 2, 28), date(2027, 3, 6), "p2p-2026", 5, 500),
    # Paid one day later, so the new rule decides.
    (date(2027, 3, 1), date(2027, 3, 6), "p2p-made-up", 3, 600),
])
def test_payment_date_decides_which_daily_amount_is_used(
    paid_on, returned_on, rule_id, late_days, amount
):
    answer = answer_for(paid_on, returned_on)
    assert [rule["id"] for rule in answer["rules"]] == [rule_id]
    assert answer["compensation"]["late_days"] == late_days
    assert answer["compensation"]["amount"] == amount
    assert f"₹{amount}" in answer["complaint"]


def test_shop_letter_uses_the_daily_amount_of_the_rule():
    rule = {**RULES["p2m-2026"], "rupees_per_day": 200}
    answer = build_answer(
        [rule], "P2M_NOT_CONFIRMED", "COMMERCIAL", date(2027, 1, 1), today=date(2027, 1, 9)
    )
    assert answer["compensation"]["amount"] == 600
    assert "₹200 per day" in answer["complaint"]
