# Exercises

Rewrite the six most important functions yourself. There are no solutions here on purpose.

## How to do each one

1. Make a practice branch once: `git switch -c practice`
2. Read the matching part of INTERVIEW.md, then close it.
3. Open a **blank file** and write the function from memory. Say out loud what each line does.
4. Paste it over the original function in the project.
5. Run the tests shown. If they fail, read the error before you look at the original.
6. Put the original back: `git restore search.py` (or the file you changed).

Turn on the environment first: `.venv\Scripts\activate`

---

## 1. Date filter

**Write:** `is_valid_on(chunk, day)` and `filter_chunks(chunks, problem, bank_type, paid_on, complained_on=None)` in `search.py`.

**It must:**
- count both the start day and the end day
- treat an `end` of `None` as "still active"
- use `paid_on` or `complained_on`, depending on the rule's `date_basis`
- skip a rule that needs a complaint date when there is none
- raise a `ValueError` for an unknown `date_basis`

**Test:** `pytest tests/test_search.py`

**Then ask yourself:** which test fails if you write `<` instead of `<=` for the end day?

## 2. Compensation

**Write:** `compensation(problem, paid_on, returned_on, today)` in `calculate.py`.

**It must:**
- allow 1 day for a person and 5 days for a shop
- count up to today if the money is not back
- never return a negative amount
- raise a `ValueError` for impossible dates and for a problem without a daily amount

**Test:** `pytest tests/test_calculate.py`

**Then ask yourself:** paid on 28 January, returned on 4 February, shop. Work it out on paper first.

## 3. Ranking by meaning

**Write:** `rank_by_meaning(question, chunks)` in `search.py`. You may use `load_model`, `embed_summary` and `sort_by_score`.

**It must:**
- turn the question into a vector of length 1
- score every rule with the dot product
- return (rule, score) pairs, best first

**Test:** `pytest tests_model/test_meaning.py`

**Then ask yourself:** what goes wrong if you forget `normalize_embeddings=True`?

## 4. BM25

**Write:** `word_rarity(word, documents)` and `bm25_scores(question, texts)` in `keyword_search.py`. You may use `split_words`, `K1` and `B`.

**It must:**
- give a rare word a higher value than a common one
- help less with each repeat of a word
- mark down texts that are longer than average
- give 0 when no word is shared

**Test:** `pytest tests/test_keyword_search.py`

**Then ask yourself:** work out the score by hand for the question "otp" and the texts "otp shared" and "shop paid".

## 5. Reciprocal Rank Fusion

**Write:** `merge_rankings(rankings, k=RRF_K)` in `search.py`.

**It must:**
- take a list of rankings, each a list of rule ids, best first
- return a dictionary of rule id and merged score
- work when a rule is missing from one ranking

**Test:** `pytest tests/test_hybrid.py`

**Then ask yourself:** rule A is 1st in one list only. Rule B is 2nd in one list and 1st in the other. Who wins, and by how much?

## 6. The LLM check

**Write:** `find_problem_in_reply(reply, rules, amount)` in `explain.py`. You may use the helper functions and patterns above it in the file.

**It must:**
- return `None` for a good reply, or a short reason for a bad one
- reject a reply with no citation, or with an id that was not retrieved
- reject a rupee amount that is not in the calculation or in a **cited** rule
- do the same for percentages and time limits
- reject money written in words, vague numbers, calendar dates, links, UPI IDs and long numbers
- for a payment to a person, reject a reply that says who receives the compensation

**Test:** `pytest tests/test_explain.py`

**Then ask yourself:** write a reply that is wrong but still passes your check. What would it take to catch it?
