"""Tests for the API and the whole answer. The model is replaced with a fake one."""

import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

import api
import explain
import rate_limit
import search

client = TestClient(api.app)
FRIEND = {"problem": "P2P_NOT_CREDITED", "bank_type": "COMMERCIAL", "paid_on": "2026-12-28"}


@pytest.fixture(autouse=True)
def fake_model_and_date(monkeypatch):
    """Use a fake ranking and a fixed date, and forget earlier requests."""
    monkeypatch.setattr(search, "rank_by_meaning", lambda q, chunks: [(c, 0.5) for c in chunks])
    monkeypatch.setattr(api, "today_in_india", lambda: date(2027, 1, 2))
    rate_limit.recent_requests.clear()


def post_answer(**changes):
    return client.post("/api/answer", json={**FRIEND, **changes})


def rule_ids(response):
    return [rule["id"] for rule in response.json()["rules"]]


# The four problems


def test_friend_did_not_get_the_money():
    response = post_answer()
    body = response.json()
    assert response.status_code == 200
    assert rule_ids(response) == ["p2p-2026"]
    assert body["compensation"]["amount"] == 400
    assert body["compensation"]["due_date"] == "2026-12-29"
    assert "4.4(a)" in body["compensation"]["note"]
    assert body["explanation"] is None
    assert body["explanation_status"] == "no_key"
    assert "₹400" in body["complaint"]


def test_shop_did_not_get_the_payment():
    response = post_answer(problem="P2M_NOT_CONFIRMED", paid_on="2026-12-20")
    assert rule_ids(response) == ["p2m-2019"]
    assert response.json()["compensation"]["amount"] == 800
    assert response.json()["compensation"]["note"] == ""


def test_fraud_has_no_daily_amount_and_1930_comes_first():
    response = post_answer(problem="FRAUD", paid_on="2027-01-01")
    assert len(rule_ids(response)) == 5
    assert response.json()["compensation"] is None
    assert "1930" in response.json()["next_steps"][0]


def test_ignored_complaint_without_a_date_uses_today():
    response = post_answer(problem="BANK_NOT_RESPONDING")
    assert rule_ids(response) == ["ombudsman-2026"]
    assert "RBI Ombudsman" in response.json()["complaint"]


def test_ignored_complaint_uses_the_old_rule_for_an_old_date():
    response = post_answer(
        problem="BANK_NOT_RESPONDING", paid_on="2026-03-01", complained_on="2026-06-30"
    )
    assert rule_ids(response) == ["ombudsman-2021"]


# Details of the answer


def test_no_rule_means_no_amount():
    body = post_answer(paid_on="2015-01-01").json()
    assert body["rules"] == []
    assert body["compensation"] is None
    assert body["explanation_status"] == "no_rule_fits"


def test_money_back_on_time_needs_no_complaint():
    body = post_answer(returned_on="2026-12-29").json()
    assert body["compensation"]["amount"] == 0
    assert body["complaint"] is None


def test_sms_details_are_put_in_the_complaint():
    complaint = post_answer(amount=1250.5, reference="700512345678").json()["complaint"]
    assert "₹1,250.50" in complaint
    assert "700512345678" in complaint
    assert "28 December 2026" in complaint


def test_wrong_llm_reply_is_replaced_by_rules_and_amount(monkeypatch):
    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.setenv(name, "https://fake.invalid")
    monkeypatch.setattr(explain, "ask_llm", lambda prompt: "You get ₹9,999 [p2p-2026].")
    body = post_answer().json()
    assert body["explanation"] is None
    assert body["explanation_status"] == "check_failed"
    assert body["compensation"]["amount"] == 400
    assert body["rules"]


# SMS


def test_analyze_reads_an_sms():
    sms = "Sent Rs.500.00 From HDFC Bank A/C *5678 On 05/01/27 Ref 700587654321"
    response = client.post("/api/analyze", json={"sms": sms})
    assert response.json() == {"amount": 500.0, "paid_on": "2027-01-05", "reference": "700587654321"}


# Wrong input


@pytest.mark.parametrize("changes, message", [
    ({"paid_on": "2027-01-03"}, "payment date cannot be in the future"),
    ({"returned_on": "2026-12-27"}, "before the payment date"),
    ({"returned_on": "2027-01-03"}, "return date cannot be in the future"),
    ({"complained_on": "2026-12-01"}, "before the payment date"),
    ({"problem": "OTHER"}, "problem"),
    ({"bank_type": "OTHER"}, "bank_type"),
    ({"paid_on": "31-02-2026"}, "paid_on"),
    ({"paid_on": None}, "paid_on"),
    ({"reference": "123"}, "reference"),
    ({"amount": -5}, "amount"),
    ({"question": "x" * 1001}, "question"),
])
def test_wrong_input_gives_a_clear_error(changes, message):
    response = post_answer(**changes)
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_error_does_not_repeat_the_sms():
    response = client.post("/api/analyze", json={"sms": "secret 9876543210 " * 200})
    assert response.status_code == 422
    assert "9876543210" not in response.text


# Other endpoints


def test_source():
    response = client.get("/api/sources/p2p-2026")
    assert response.json()["url"].startswith("https://web.rbi.org.in/")
    assert client.get("/api/sources/no-such-rule").status_code == 404


def test_health():
    health = client.get("/api/health").json()
    assert health == {"status": "ok", "rules": len(api.CHUNKS), "llm_configured": False}


# Rate limit


def test_too_many_requests_are_stopped():
    for _ in range(rate_limit.MAX_REQUESTS):
        assert client.post("/api/analyze", json={"sms": "hello"}).status_code == 200
    response = client.post("/api/analyze", json={"sms": "hello"})
    assert response.status_code == 429
    assert "wait" in response.json()["detail"]


def test_limit_ends_after_one_minute_and_is_per_address():
    for _ in range(rate_limit.MAX_REQUESTS):
        assert rate_limit.is_allowed("a", now=0)
    assert not rate_limit.is_allowed("a", now=59)
    assert rate_limit.is_allowed("b", now=59)
    assert rate_limit.is_allowed("a", now=60)


def test_analyze_explains_a_refund_sms():
    sms = "Refund of Rs 500 is credited to your A/C XX1234 on 10-01-27. Ref 701012345678"
    body = client.post("/api/analyze", json={"sms": sms}).json()
    assert body["paid_on"] is None
    assert "not about your payment" in body["message"]


def test_llm_gets_every_filtered_rule_and_may_cite_the_last_one(monkeypatch):
    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.setenv(name, "https://fake.invalid")
    prompts = []

    def fake_llm(prompt):
        prompts.append(prompt)
        last_id = re.findall(r"^\[(.+?)\]", prompt, re.M)[-1]
        return f"This rule applies to you [{last_id}]."

    monkeypatch.setattr(explain, "ask_llm", fake_llm)
    response = post_answer(problem="FRAUD", paid_on="2027-01-01")
    assert len(rule_ids(response)) == 5
    assert all(f"[{rule_id}]" in prompts[0] for rule_id in rule_ids(response))
    assert rule_ids(response)[-1] in response.json()["explanation"]
    assert response.json()["explanation_status"] == "ok"


# Notices about the limits of the rules


OLD_FRAUD_NOTICE = (
    "These rules are about payments you did not authorise. If you approved the payment yourself, "
    "they may not cover you. Report it anyway and ask your bank."
)
NEW_FRAUD_NOTICE = (
    "If you approved the payment yourself because of a scam, RBI's rules do not clearly say "
    "you are covered. Report it anyway and ask your bank. "
    "If you were threatened or forced, RBI's definition of fraud includes this kind of payment. "
    "What you get back still depends on the rules below."
)


@pytest.mark.parametrize("paid_on, notice", [
    ("2018-01-01", OLD_FRAUD_NOTICE),
    ("2026-12-31", OLD_FRAUD_NOTICE),
    ("2027-01-01", NEW_FRAUD_NOTICE),
])
def test_payment_date_decides_which_fraud_notice_is_shown(paid_on, notice):
    assert post_answer(problem="FRAUD", paid_on=paid_on).json()["notices"] == [notice]


@pytest.mark.parametrize("bank_type, is_shown", [("UCB", True), ("RCB", False), ("COMMERCIAL", False)])
def test_urban_cooperative_banks_get_the_50_crore_notice(bank_type, is_shown):
    notices = post_answer(problem="BANK_NOT_RESPONDING", bank_type=bank_type).json()["notices"]
    assert len(notices) == is_shown
    if is_shown:
        assert "deposits of Rs.50 crore or more" in notices[0]


def test_old_ombudsman_rule_also_has_the_50_crore_notice():
    response = post_answer(
        problem="BANK_NOT_RESPONDING", bank_type="UCB", paid_on="2026-03-01", complained_on="2026-06-30"
    )
    assert rule_ids(response) == ["ombudsman-2021"]
    assert len(response.json()["notices"]) == 1


def test_failed_payment_has_no_notice():
    assert post_answer(bank_type="UCB").json()["notices"] == []
