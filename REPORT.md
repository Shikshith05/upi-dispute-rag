# Report: 2 January 2027

All eight stages are written and pushed to the branch `complete-app`. `main` on GitHub was not changed. Three things are still open: the real LLM was not tested, there are no real evaluation questions, and the Docker image was not built.

## Fixes added after the first report

1. **Evaluation:** three new rows: "keyword + filters", "meaning + filters" and "hybrid + problem and bank filters, no date". The four old rows are still there. INTERVIEW.md, part 11, says what each comparison proves.
2. **LLM checks:** a reply is now also rejected if a number of days, a percentage or a time limit is not in the calculation or a cited rule, or if it says who receives the compensation for a payment to a person. "Within 30 days" and "Your friend will receive ₹400" are both tested. Vague numbers ("a few days") and calendar dates are rejected too.
3. **Complaint letter:** for a payment to a person, it asks the bank to pay any compensation due under RBI's rules and to confirm who will receive it.

## What works

- All four problems, from the first screen to the complaint letter, in a real browser with the real backend.
- All 23 rules have a plain summary. Their official text was compared with the source pages and matches.
- Date filter, compensation, SMS reading, hybrid search, and the checks on the LLM's reply.
- The API, with input checks and a rate limit.
- The command-line app, `ask.py`.

**One problem you did not know about:** every RBI link in `chunks.jsonl` had stopped working. They all opened the RBI home page. They now point to the same documents on RBI's classic site, `web.rbi.org.in`.

## Scores before and after the summaries

| Question | Before | After |
|---|---|---|
| I sent money to my friend but they did not receive it | 0.245 | 0.519 |
| I shared my OTP with a caller and money was taken from my account (2027) | negligence rule 4th | negligence rule 1st |

More examples are in DECISIONS.md. These questions were used while writing the summaries, so they do not measure general quality.

## Real test output

```
pytest tests          199 passed, 1 warning in 0.87s
pytest tests_model    6 passed, 1 warning in 6.21s
```

The warning comes from FastAPI's own test tool.

Browser check in Microsoft Edge, phone size. It was run twice: with the development server, and with the built version served by FastAPI.

```
PASS checkFriend               SMS fills in the date, ₹400, source link, copy complaint
PASS checkShop                 money came back late, ₹500
PASS checkFraud                1930 warning before any form, negligence rule first
PASS checkIgnoredComplaint     empty Ombudsman date works
PASS checkErrorsAndLoading     empty form, wrong dates, no connection
PASS checkExplanationIsShown   uses a fake explanation
PASS checkKeyboardAndLook      colours, font, 28px corners, 48px buttons, labels
```

All servers were stopped afterwards. None of your old tests was changed or removed.

The evaluation script runs on the 10 AI-written questions. Its scores are not shown here, because they say nothing about real performance.

## What was not tested

- **A real LLM.** Every LLM reply in the tests was fake. So we do not know how many good replies the strict new checks will reject.
- **Search quality** with real questions.
- **The Docker image.** It was never built.
- **Real bank messages.** The test messages are made up.
- **A real phone, a real screen reader, and browsers other than Edge.**
- **A fresh installation** from `requirements.txt` on another computer.

## What you must do yourself

1. Write at least 30 questions in `eval/questions.jsonl`. Read `eval/README.md` first. Then run `python eval/run_eval.py`.
2. Get an LLM key, copy `.env.example` to `.env`, and read about 20 real replies next to their rules. Count how many are rejected. If it is more than a few, improve the prompt before you loosen a check.
3. Read the 23 summaries in `chunks.jsonl` next to the official text. They were written by AI, and nobody with legal knowledge has checked them.
4. Learn the 8 MUST KNOW parts in INTERVIEW.md, then do EXERCISES.md.
5. Read the code, then open a pull request from `complete-app` to `main` if you are happy with it.
6. Build the Docker image before you deploy.

## Disk space

| Folder | Size |
|---|---|
| `.venv` | 1,668 MB |
| `frontend/node_modules` | 66 MB |
| Everything else | about 1 MB |

D: had 215.9 GB free at the start, so the disk is not nearly full. Check C: instead: it had 28.5 GB free. Nothing was installed in global Python or in `D:\prime\torch_gpu`. Temporary files were deleted.

## The 3 weakest parts

1. **There is no proof that the search is good.** In particular, nothing shows yet that hybrid search beats meaning search alone. On the AI-written practice questions, "hybrid + filters" did not beat "meaning + filters". Ten questions prove nothing, but compare those two rows first when you have real questions. If hybrid is not better, say so in interviews. That is a strong answer.
2. **The LLM check does not understand meaning.** It now checks numbers, time limits and who gets the money, but "The compensation is ₹100 in total [p2p-2026]" still passes, and the rule says ₹100 *per day*. Unusual wording can also get past the check on who gets the money.
3. **The answer depends on the first choice and on the file.** If the user picks the wrong problem or bank type, the right rule is removed before the search. If RBI changes a rule, someone must update `chunks.jsonl` by hand.
