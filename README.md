# UPI Problem Helper

A UPI payment went wrong. Which RBI rule applies, how much compensation is possible, and what should you do next? This app answers that from 23 official rules, and links to every source.

**General information, not legal advice.** This project was built with [Claude Code](https://claude.com/claude-code).

| Choose the problem | Add details | Get the answer | Fraud: act first |
|---|---|---|---|
| <img src="docs/screenshots/1-problem.png" width="200" alt="Screen with four large buttons for the four problems"> | <img src="docs/screenshots/2-details.png" width="200" alt="Form with bank type, SMS and payment date"> | <img src="docs/screenshots/3-answer.png" width="200" alt="Answer with possible compensation, next steps, rule and complaint"> | <img src="docs/screenshots/4-fraud.png" width="200" alt="Warning to call 1930 and the bank now"> |

## What it does

- Covers four problems: a friend did not get the money, a shop did not get the payment, fraud, and an ignored complaint.
- Uses the rule that was active **on your date**. RBI changed its rules on 24 December 2026 and 1 January 2027.
- Works out the possible compensation with plain Python, never with an LLM.
- Reads the amount, date and UPI reference from a bank SMS. The SMS is not saved, logged or sent to an LLM.
- Writes a complaint that you can copy.

## How it works

```
problem, bank, dates, a few words
        |
        v
1. Filter     keep rules for this problem, bank type and date
2. Rank       BM25 keywords + meaning (all-MiniLM-L6-v2), merged with RRF
3. Calculate  daily amount from the rule x late days, in plain Python
4. Explain    an LLM explains the rules that are left (optional)
5. Check      reject the text if a rule id, amount, % or time limit is not ours
        |
        v
amount, explanation, next steps, rules with links, complaint
```

Without an LLM key, or if a check fails, the app shows the rules and the amount without the LLM text.

| File | Job |
|---|---|
| `backend/chunks.jsonl` | The 23 rules: official text, plain summary, dates, daily amount, source |
| `backend/search.py`, `keyword_search.py` | Date filter, meaning search, BM25, RRF |
| `backend/calculate.py` | Compensation |
| `backend/sms.py` | Read an SMS, hide private details |
| `backend/explain.py` | LLM prompt and API call |
| `backend/reply_checks.py` | Checks on the LLM's reply |
| `backend/messages.py` | Next steps and complaint letter |
| `backend/answer.py` | Puts the steps together |
| `backend/api.py`, `rate_limit.py` | Web API |
| `backend/ask.py` | Command-line version |
| `frontend/` | React app |
| `eval/` | Search evaluation |

## Run it

You need Python 3.11 and Node.js 22. These commands are for Windows PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install --no-cache-dir -r requirements.txt
uvicorn api:app --app-dir backend
```

The first start downloads the model (about 90 MB). Then, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173.

To use one server only, run `npm run build` in `frontend`, restart the server, and open http://127.0.0.1:8000.

**LLM (optional).** Copy `.env.example` to `.env` and fill in the three values. Any API in the OpenAI "chat completions" format should work.

**Command line.** `python backend/ask.py`

## Test it

```powershell
pytest                # all tests
pytest tests          # fast tests, no model. GitHub runs these on every push
cd frontend; npm run e2e    # browser check in Edge; start both servers first
```

## Evaluation

`python eval/run_eval.py` compares keyword, meaning and hybrid search, with and without the filters. **There are no results yet**, because `eval/questions.jsonl` is still empty. See [eval/README.md](eval/README.md).

## API

| Endpoint | Job |
|---|---|
| `POST /api/analyze` | `{"sms": "..."}` gives the amount, date and reference |
| `POST /api/answer` | Problem, bank type and dates give the full answer |
| `GET /api/sources/{id}` | One rule with its official text and link |
| `GET /api/health` | Is the server running? |

Try them at http://127.0.0.1:8000/docs. Each address can send 30 POST requests a minute.

## Deploy it

Not deployed yet, and the Docker image has not been built or tested.

1. Build: `docker build -t upi-problem-helper .`
2. Run: `docker run -p 8000:8000 upi-problem-helper`, then open http://localhost:8000. Add `--env-file .env` if you have an LLM key.
3. Push the image to a host that runs containers. PyTorch and the model stay in memory, so very small free plans may not be enough.
4. Set the three `LLM_` values in the host's secret settings, never in the image.
5. Turn on HTTPS. Behind a proxy, also set uvicorn's `--proxy-headers` and `--forwarded-allow-ips`, or all users will share one rate limit.

## Known limits

- **The LLM step was tested only with fake replies.** No real LLM has been used.
- **Search quality is not measured yet** with real questions.
- **An LLM reply with correct numbers can still be wrong.** The checks look at rule ids, numbers and a few risky phrases, not at meaning. For example, "You shared your OTP, but you lose nothing if you report it within 5 calendar days [fraud-third-party-breach-2027]" passes every check. The rule and the 5 days are real, but that rule is for failures outside your control. Sharing an OTP counts as carelessness, so a different rule applies. Always read the rule itself. The checks are also strict, so they reject some good replies.
- **RBI does not say clearly who receives the ₹100 per day** in a person-to-person transfer: see paras 4.4(a) and 4.8. The app shows both.
- **Approved scam payments are unclear.** If you approved the payment yourself because of a scam, RBI's rules from 1 January 2027 do not clearly say you are covered. Para 4(15A) includes approval "under coercion or duress", so being threatened or forced counts as fraud, but it does not mention approval because of a lie. The older rules are about payments you did not authorise, so they may not cover a payment you approved. The app says this on fraud answers.
- **Some dates are our reading of RBI's words.** See `to_check` in `backend/chunks.jsonl`. The fraud wording comes from the commercial bank directions; other banks have their own with matching wording.
- **Rules can change.** Nothing updates `backend/chunks.jsonl` automatically. Last checked against the sources on 2 January 2027.
- **English only.**
- **SMS reading was tested with made-up messages**, in the style of SBI, HDFC and ICICI.
