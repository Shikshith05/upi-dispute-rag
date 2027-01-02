# Decisions

Choices made while completing the project without asking, and why. Newest stages are at the bottom.

## Setup

- **Branch:** local `main` was fast-forwarded to GitHub's `main` (which already had `first-stage` merged). All new work is on `complete-app`. `main` was not changed on GitHub.
- **Disk:** D: had 215.9 GB free, so the "6 GB or more" path was used: CPU-only torch in `.venv`. Nothing in `D:\prime\torch_gpu` was changed.
- **Python 3.11**, the same version `torch_gpu` uses, so torch 2.5.1 has a matching build.
- **Model:** `all-MiniLM-L6-v2` was already in `D:\huggingface`. It was only read.

## Stage 1: fixes

- **RBI links.** All `www.rbi.org.in` links in `chunks.jsonl` now redirect to the RBI home page. The same documents open on RBI's own classic site, `web.rbi.org.in`, so the links were changed to that host. The normal page for the 2025 directions shows only a title, so those four rules link to RBI's saved version of 28 November 2025.
- **Official wording checked.** All 23 `text` fields were compared with the source pages on 2 January 2027. All match, apart from table headings, line breaks and clause letters. No `text`, date, source name or `to_check` note was changed.
- **The two Ombudsman rules** still come from the DBS and SBI copies, as before. Your notes in `to_check` still apply.
- **Table 1 amounts** (₹5,000 / ₹10,000 / ₹25,000) come from the 2017 circulars and the 2025 directions. The summary shortens the list of account types. The full list is behind the source link. The co-operative bank circular does not list credit cards above ₹5 lakh.
- **OTP as an example of carelessness.** RBI's 2026 amendment, para 4(20C), names giving someone your PIN, password or OTP. The older rules say "payment credentials", which covers the same thing.
- **Same summary for old and new versions of a rule.** When the meaning is the same, the summary is the same. Choosing the right version is the date filter's job, not the search's job.
- **Empty Ombudsman date = today** is set where the user is asked, not inside `filter_chunks`. The filter still skips the rule when it gets no date, so the old test for that is unchanged.
- **Who gets the ₹100 per day?** Para 4.4(a) says the beneficiary. Para 4.8 says the customer's account. The app says "Possible compensation" and shows both.
- **Model tests are in `tests_model/`.** An existing test checks that the model is *not* loaded when no rule matches. It only works if nothing else loaded the model first, so the model tests run last.

### Scores before and after using `summary`

Model `all-MiniLM-L6-v2`, commercial bank, payment on 2027-01-01. Scores are cosine similarity.

| Question | Before (official text) | After (summary) |
|---|---|---|
| I sent money to my friend but they did not receive it | `p2p-2026` 0.245 | `p2p-2026` **0.519** |
| I shared my OTP with a caller and money was taken from my account | negligence rule **4th**, 0.306 | negligence rule **1st**, 0.667 |
| Someone called me, I told them the OTP and lost money | negligence rule **4th**, 0.307 | negligence rule **1st**, 0.644 |
| I gave my OTP to a stranger | negligence rule **4th**, 0.119 | negligence rule **1st**, 0.431 |
| The shop says it did not get my payment | `p2m-2026` 0.330 | `p2m-2026` **0.573** |
| My bank is not replying to my complaint | `ombudsman-2026` 0.504 | `ombudsman-2026` **0.710** |

You saw the negligence rule in 3rd place. My OTP sentences are worded differently from yours, which is probably why I saw 4th. These few questions were used while writing the summaries, so they show the fix works, not how good the search is in general.

## Stage 2: SMS reading

- **Regular expressions, not an LLM.** Bank messages have a small set of shapes, and this way the SMS never leaves the machine.
- **Phone or reference?** A phone number with 91 in front has 12 digits, like a UPI reference. A number after "Ref", "RRN" or "UTR" is trusted. A 12-digit number without such a word is skipped if it looks like 91 + a mobile number.
- **The reference is masked too** before anything goes to the LLM, because the LLM does not need it. Every number of 9 or more digits is hidden.
- **Names are not masked.** Finding names reliably needs a language model. The SMS itself is never sent to the LLM; only the user's own description is, after masking.
- **Year-first dates** (2027-01-05) are ignored, because you asked for day first. They are not misread as another date.
- The test messages are made up. They copy the style of SBI, HDFC and ICICI messages but are not real ones.

## Stage 3: hybrid search

- **BM25 settings:** the usual k1 = 1.5 and b = 0.75. They were not tuned, because there are no real test questions yet.
- **Common words are ignored** using a short fixed list. There is no stemming, so "received" and "receive" are different words. Meaning search covers that.
- **Word rarity comes from all 23 rules**, not from the few that pass the filter. Five rules are too few to tell which words are rare.
- **Rules with no shared word are not in the keyword list**, so they get nothing from it. Otherwise a rule would gain points for its position in the file.
- **Ties** after merging keep the meaning order.
- **The score shown to users is still the meaning score** (0 to 1). The merged score is about 0.03 for the best possible rule, which means nothing to a reader. So the scores may not be in falling order.

## Stage 4: LLM explanation

- **The real LLM was not tested.** There is no key. Every LLM test uses a fake reply.
- **No OpenAI package.** One `httpx.post` is enough, and `httpx` was already installed with the other packages.
- **Three extra checks** beyond the two you asked for. A reply is also rejected if it cites nothing, writes money in words ("nine hundred"), or has a link, UPI ID or phone number. The last one matters because a prompt injection could try to send a worried user to a scammer.
- **A rejected reply is not retried.** The rules and the amount are shown instead, so the user always gets an answer.
- **The payment amount is not sent to the LLM.** If the LLM repeats an amount from the user's own text, the check rejects it. That is a harmless false alarm.
- **Only the summaries are sent**, not RBI's long text. The check accepts amounts from either.

## Stage 5: evaluation

- **`eval/questions.jsonl` is empty.** The instructions are in `eval/README.md`, because a JSONL file has no standard way to hold comments.
- **The 10 questions in `dev_questions.jsonl` are AI-written** and only check that the script runs. Their scores are not in the README, and should not go on a CV.
- **The first three methods search all 23 rules** and do not get the problem, bank type or date. Only the last one does, as in the app. That shows what the filters add.
- **Old and new versions of a rule tie** when the summaries are the same. Without filters, the one that comes first in the file wins, which is the older one. So the first three methods are nearly guessing on date questions, and that is the point of the comparison.
- **Each search is timed 20 times** after the model is loaded, so p95 is not decided by one slow moment.

## Stage 6: API

- **`/api/analyze` reads the SMS** and returns only the amount, date and reference. **`/api/answer` does the rest.** This way the SMS is sent once and is never mixed with the rules or the LLM.
- **No rule, no amount.** If no rule covers the date, no compensation is shown. The ₹100 comes from a rule, so it needs one.
- **"Today" is today in India**, even if the server runs elsewhere.
- **Rate limit:** 30 requests per minute for each address, kept in memory. It resets on restart, and behind a proxy all users may share one address.
- **Error messages never repeat the input**, because it could be a private SMS. FastAPI repeats it by default.
- **Next steps and the complaint letter are fixed texts**, not LLM text, so they are always safe to copy. The fraud letter does not say who is at fault, because the user may have shared an OTP.
- **The 1930 helpline, cybercrime.gov.in, cms.rbi.org.in and 14448** were checked against the RBI documents.
- **`ask.py` (command line) still works**, without the SMS or complaint letter.
- **A warning about `httpx2`** appears in the tests. It comes from FastAPI's test tool and does not affect the app.

## Stage 7: front end

- **Fraud gets its own screen** with "Call 1930 and your bank now" before the form. The message appears again on the answer screen.
- **"What happened?" was added to the second screen.** You did not list it, but without it, search has nothing to rank the five fraud rules with. It is optional.
- **The SMS fills in the payment date.** The amount and reference from it go only into the complaint letter.
- **The bank numbers are not in the app**, because a wrong or old number would be dangerous. It says to use the number on the card.
- **Figtree is packed with the app** (`@fontsource/figtree`), so the browser does not contact Google.
- **No extra front-end libraries:** no router and no state library. `App.jsx` remembers which screen is open.
- **Browser check:** `playwright-core` drives the Microsoft Edge that is already installed. No browser was downloaded.
- **npm's cache** was kept inside the project during installation and then deleted.

## Stage 8: finish

- **The Docker image was not built.** Docker is installed, but a build writes several GB outside this folder, and you asked me to stay inside it.
- **One container** serves both the API and the built front end, so no CORS settings are needed.
- **`requirements.txt` was made on Windows.** It includes `colorama`, which Linux does not need but can install.
- **Exercises were checked:** for each one, the function was emptied in a temporary copy, and its tests failed as they should.

## Follow-up fixes

### Evaluation

- **Three rows were added,** and the four old rows were kept. Before, "hybrid + filters" had no filtered row to compare with, so nobody could tell if the merge or the filters helped.
- **Each search is now timed 10 times instead of 20,** because there are seven rows. With 30 questions, that is still 300 times per row.
- **"keyword + filters" can return fewer rules** than the other filtered rows, because rules with no shared word are left out. That is how keyword search works in the app too.

### LLM checks

- **Days late count as "in the calculation".** The prompt now says "₹400 (4 days late, ₹100 per day)", so "4 days late" passes and "9 days late" does not.
- **Working days and days are different.** If a rule says "3 working days", the reply may not say "3 days". "Calendar days" and "days" are the same.
- **Calendar dates are always rejected.** The prompt contains none, so any date in a reply is made up. The screen already shows the right due date.
- **Vague numbers** ("a few days", "half") are rejected, because code cannot compare them with a rule.
- **Who receives the compensation** is checked sentence by sentence, only for payments to a person. A sentence about compensation may not mention any person or account. This also rejects some harmless sentences. I chose that because a wrong promise about money is worse than a missing explanation. The prompt tells the LLM about this.

### Complaint letter

- **For a payment to a person,** the letter asks the bank to pay any compensation due under RBI's rules and to confirm who will receive it. It no longer sounds as if the sender must get it. The amount is still there as "by my count". The shop letter is unchanged.

## Final clean-up

File names in the older sections above are from before the move to `backend/`.

- **The 2019 circular says the same two things under other numbers:** Annex, paragraph 1(a) (the penalty goes to the beneficiary) and paragraph 5 (the customer's account). This was checked on RBI's page. The numbers are now stored in each P2P rule. A P2P rule without them gets a note without numbers.
- **Credit, refund and reversal SMS:** the first word about money decides. "Debited... RAMESH credited" starts with "debited", so it is a payment. A refund word anywhere means money came back, except after "will be". If the app is wrong, it only asks the user to type the date.
- **Back while loading:** a late answer is ignored. "Read SMS" had the same problem, because a late result could fill in the next form, so it got the same fix.
- **The daily values are in the rule** (`days_allowed`, `rupees_per_day`). The shop's next step no longer says "5 days", because that was another fixed copy.
- **Late days are counted once** and passed on with the amount. The API now also returns `late_days`, `rupees_per_day` and each rule's search `score`.
- **`ask.py` uses `build_answer`,** so it also shows the LLM's explanation if there is a key. If the dates are impossible, it now stops with a message, like the API.
- **Reply checks were moved, not changed.** A script compared the code before and after the move.
- **The GitHub workflow** installs four packages, with versions from `requirements.txt`. The tests in `tests_model/` need torch, so they only run on a laptop.
