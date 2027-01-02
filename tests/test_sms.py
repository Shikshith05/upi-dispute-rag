"""Tests for reading and masking a bank SMS. All messages are made up."""

from datetime import date

import pytest

from sms import (
    NOT_A_PAYMENT,
    find_amount,
    find_date,
    find_reference,
    is_money_coming_in,
    mask_private_details,
    read_sms,
)

SBI = (
    "Dear UPI user A/C X1234 debited by 500.0 on date 05Jan27 trf to RAVI KUMAR "
    "Refno 700512345678. If not u? call 1800111109. -SBI"
)
HDFC = (
    "Sent Rs.1,250.50 From HDFC Bank A/C *5678 To RAVI On 05/01/27 Ref 700587654321 "
    "Not You? Call 18002586161/SMS BLOCK UPI to 7308080808"
)
ICICI = (
    "ICICI Bank Acct XX901 debited for Rs 2000.00 on 28-Dec-26; SHOP credited. "
    "UPI:636212345678. Call 18002662 for dispute."
)


def test_hdfc_message():
    assert read_sms(HDFC) == {
        "amount": 1250.50, "paid_on": date(2027, 1, 5), "reference": "700587654321",
    }


def test_icici_message():
    assert read_sms(ICICI) == {
        "amount": 2000.0, "paid_on": date(2026, 12, 28), "reference": "636212345678",
    }


def test_sbi_message_without_rupee_sign():
    assert read_sms(SBI) == {
        "amount": 500.0, "paid_on": date(2027, 1, 5), "reference": "700512345678",
    }


def test_nothing_found_gives_none():
    assert read_sms("Hello, how are you?") == {"amount": None, "paid_on": None, "reference": None}


def test_balance_is_not_the_amount():
    assert find_amount("Avl Bal Rs 9,000.00. Rs 250 debited") == 250.0
    assert find_amount("Available balance is INR 9000") is None


@pytest.mark.parametrize("text", [
    "05-01-2027", "05/01/27", "5.1.2027", "05Jan27", "05-Jan-2027", "5 January 2027",
])
def test_day_comes_first(text):
    assert find_date(f"debited on {text} via UPI") == date(2027, 1, 5)


def test_impossible_dates_are_skipped():
    assert find_date("on 31-02-2027") is None
    assert find_date("on 12-25-2026") is None


def test_year_first_date_is_not_misread():
    assert find_date("on 2027-01-05") is None


@pytest.mark.parametrize("text", [
    "Call 919876543210", "Call +919876543210", "Call 9876543210", "UPI help: +919876543210",
    "Not you? SMS BLOCK UPI to 919876543210",
    "Call UPI 919876543210",
])
def test_phone_number_is_not_a_reference(text):
    assert find_reference(text) is None


def test_reference_is_found_after_a_phone_number():
    assert find_reference("Call 919876543210. UPI Ref No 700512345678") == "700512345678"


def test_labelled_reference_that_looks_like_a_phone_is_kept():
    assert find_reference("UPI Ref No 919876543210") == "919876543210"


def test_longer_numbers_are_not_references():
    assert find_reference("Account 1234567890123456") is None


@pytest.mark.parametrize("secret", [
    "9876543210", "+91 98765 43210", "919876543210", "ravi.k@okaxis", "9876543210@ybl",
    "XX1234", "*5678", "123456789012345", "1234 5678 9012 3456",
])
def test_private_details_are_hidden(secret):
    masked = mask_private_details(f"Money from A/C {secret} is gone")
    assert secret not in masked
    assert "[" in masked


def test_masking_keeps_amounts_and_dates():
    text = "I paid Rs 1,250.50 on 05-01-2027 at 10:22 and called 1930"
    assert mask_private_details(text) == text


def test_account_number_words_are_handled():
    assert "4321" not in mask_private_details("my account number is 4321")
    assert "4321" not in mask_private_details("account ending with 4321")


def test_bank_messages_keep_no_private_numbers():
    for sms in (SBI, HDFC, ICICI):
        masked = mask_private_details(sms)
        for secret in ("1234 ", "5678 ", "XX901", "7308080808", "700587654321", "636212345678"):
            assert secret not in masked


@pytest.mark.parametrize("sms", [
    "Your A/C XX1234 is credited with Rs 500.00 on 10-01-27 by UPI from RAMESH. Ref 701012345678",
    "You have received Rs 500 sent by RAMESH on 10-01-27. UPI Ref 701012345678",
    "Dear Customer, your A/C X1234 has a credit by UPI of Rs 500.00 on 10/01/27",
    "Refund of Rs 500 for your payment to SHOP is processed on 10-01-27. Ref 701012345678",
    "Rs 500 debited on 05-01-27 has been reversed to your A/C XX1234 on 10-01-27",
    "UPI reversal: Rs 500.00 added to A/C XX1234 on 10Jan27",
])
def test_money_coming_in_does_not_fill_in_the_payment(sms):
    assert read_sms(sms) == {
        "amount": None, "paid_on": None, "reference": None, "message": NOT_A_PAYMENT,
    }


def test_debited_and_ramesh_credited_is_still_a_payment():
    sms = "A/C XX1234 debited for Rs 500.00 on 05-01-27; RAMESH credited. UPI:700512345678"
    assert read_sms(sms) == {
        "amount": 500.0, "paid_on": date(2027, 1, 5), "reference": "700512345678",
    }


@pytest.mark.parametrize("sms", [
    SBI, HDFC, ICICI,
    "Rs 500 spent on your Credit Card XX1234 on 05-01-27 at SHOP",
    "UPI payment failed. Rs 500 debited on 05-01-27 will be reversed in 5 days",
    "Rs 500 on 05-01-27, UPI Ref 700512345678",
])
def test_payment_messages_are_not_money_coming_in(sms):
    assert not is_money_coming_in(sms)
