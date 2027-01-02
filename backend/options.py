"""The problems and bank types a user can choose. The keys match chunks.jsonl."""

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

# A UPI payment that left the account but did not arrive. These can have daily compensation.
FAILED_PAYMENTS = ("P2P_NOT_CREDITED", "P2M_NOT_CONFIRMED")
