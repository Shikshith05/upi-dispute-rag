# Test questions

`questions.jsonl` is empty on purpose. **Write your questions there yourself.** Results from questions written by the same AI that wrote the rule summaries would look better than they should.

## How to write good questions

1. Write the way a real person would: short, messy, with everyday words. Ask friends and family for theirs.
2. Write the question **before** you look at the rule summaries. Do not copy words from them.
3. Aim for at least 30 questions. Cover all four problems.
4. Make at least 10 of them date questions, near the days when rules changed: 2025-11-28, 2026-07-01, 2026-12-24 and 2027-01-01.
5. Decide the right rule by reading RBI's official `text`, not by running the search.
6. Do not change a question because the search gets it wrong. That is what you want to find out.

## Format

One question per line, as JSON. Lines that start with `#` are ignored.

```json
{"question": "my friend says money not come but my account is cut", "problem": "P2P_NOT_CREDITED", "bank_type": "COMMERCIAL", "paid_on": "2026-12-20", "complained_on": null, "expected_ids": ["p2p-2019"], "is_date_question": true}
```

| Field | Meaning |
|---|---|
| `question` | What the person types |
| `problem` | `P2P_NOT_CREDITED`, `P2M_NOT_CONFIRMED`, `FRAUD` or `BANK_NOT_RESPONDING` |
| `bank_type` | `COMMERCIAL`, `SMALL_FINANCE`, `PAYMENTS`, `LOCAL_AREA`, `RRB`, `UCB` or `RCB` |
| `paid_on` | Payment date, as YYYY-MM-DD |
| `complained_on` | The day of the Ombudsman complaint, or `null`. Needed for `BANK_NOT_RESPONDING`. |
| `expected_ids` | The ids of the right rules from `backend/chunks.jsonl`. Use one id if you can. |
| `is_date_question` | `true` if an older or newer version of the rule exists, so the date decides the answer |

## Run it

```
python eval/run_eval.py                            # your questions
python eval/run_eval.py eval/dev_questions.jsonl   # AI-written, for checking the script only
```

## What the numbers mean

- **Recall@1**: how much of the right answer is in 1st place. With one right rule, this is the share of questions where it came first.
- **Recall@3**: the same for the first 3 places.
- **Date questions correct**: for date questions, the share where the rule in 1st place is a right one. An old version of the rule counts as wrong.
- **p95 time**: 95% of searches were faster than this. Loading the model is not included.

## The seven rows

| Row | Rules it searches |
|---|---|
| keyword only, meaning only, hybrid | All 23 rules |
| keyword + filters, meaning + filters, hybrid + filters | Rules for this problem, bank type and date |
| hybrid + problem and bank filters, no date | Rules for this problem and bank type, old and new |

"hybrid + filters" is what the app does.

| Compare | What a difference shows |
|---|---|
| keyword + filters, meaning + filters, hybrid + filters | Whether merging the two rankings helps in the app |
| hybrid + problem and bank filters, no date, and hybrid + filters | What the date filter adds by itself |
| hybrid, and hybrid + problem and bank filters, no date | How much the user's own choices help |
| keyword only, meaning only, hybrid | How good the ranking is without any filter |

Recall@5 is not reported. The filters leave 5 rules or fewer, so it would always look perfect.
