import { useState } from "react";
import { formatDate, formatRupees } from "./format.js";

const WHY_NO_EXPLANATION = {
  no_key: "The written explanation is turned off. The rule below is in simple words.",
  llm_error: "We could not get a written explanation. The rule below is in simple words.",
  check_failed: "The written explanation did not pass our checks, so we left it out. Use the rule below.",
  no_rule_fits: "The rules below may not fit your problem. Please read them carefully.",
};

// Turn web addresses inside a text into links.
function TextWithLinks({ text }) {
  const parts = text.split(/(https:\/\/[a-z.]+[a-z])/);
  return parts.map((part, index) =>
    part.startsWith("https://") ? (
      <a key={index} href={part} target="_blank" rel="noreferrer">
        {part.replace("https://", "")}
      </a>
    ) : (
      part
    ),
  );
}

function PossibleAmount({ compensation }) {
  const { amount, due_date, counted_to, still_counting, note } = compensation;
  const isLate = amount > 0;
  return (
    <section className="amount" aria-labelledby="amount-title">
      <h2 id="amount-title">Possible compensation</h2>
      <p className="big">{formatRupees(amount)}</p>
      <p>
        The money had to come back by {formatDate(due_date)}.{" "}
        {still_counting && `Counted up to today, ${formatDate(counted_to)}.`}
        {!still_counting && !isLate && "It came back on time, so there is no compensation."}
        {!still_counting && isLate && `It came back on ${formatDate(counted_to)}.`}
      </p>
      {isLate && note && <p className="note">{note}</p>}
    </section>
  );
}

function Rule({ rule }) {
  return (
    <article className="rule">
      <p>{rule.summary}</p>
      <details>
        <summary>Read RBI's official words</summary>
        <blockquote>{rule.text}</blockquote>
        <p className="hint">{rule.source}</p>
      </details>
      <p className="hint">
        For dates from {formatDate(rule.start)} {rule.end ? `to ${formatDate(rule.end)}` : "until now"}.
        Rule id: {rule.id}
      </p>
      <a href={rule.url} target="_blank" rel="noreferrer">
        Open the source<span className="hidden"> of rule {rule.id} in a new tab</span>
      </a>
    </article>
  );
}

function Rules({ rules }) {
  const [best, ...others] = rules;
  return (
    <section aria-labelledby="rules-title">
      <h2 id="rules-title">The rule</h2>
      <Rule rule={best} />
      {others.length > 0 && (
        <details className="more">
          <summary>
            {others.length} more {others.length === 1 ? "rule" : "rules"} for this date
          </summary>
          {others.map((rule) => (
            <Rule key={rule.id} rule={rule} />
          ))}
        </details>
      )}
    </section>
  );
}

function Complaint({ text }) {
  const [complaint, setComplaint] = useState(text);
  const [message, setMessage] = useState("");

  async function copy() {
    try {
      await navigator.clipboard.writeText(complaint);
      setMessage("Copied. Paste it in an email or a letter.");
    } catch {
      setMessage("We could not copy it. Select the text in the box and copy it yourself.");
    }
  }

  return (
    <section aria-labelledby="complaint-title">
      <h2 id="complaint-title">Your complaint</h2>
      <label htmlFor="complaint">Fill in the parts in [brackets]</label>
      <textarea
        id="complaint"
        rows={12}
        value={complaint}
        onChange={(event) => setComplaint(event.target.value)}
      />
      <button type="button" onClick={copy}>
        Copy complaint
      </button>
      <p role="status" className="found">
        {message}
      </p>
    </section>
  );
}

export default function AnswerScreen({ problem, answer, onBack, onStartAgain }) {
  const hasRules = answer.rules.length > 0;
  return (
    <div className="answer">
      <h1 tabIndex={-1}>Your answer</h1>
      {problem === "FRAUD" && (
        <p className="urgent small">
          <strong>Call 1930 and your bank now</strong>, if you have not done it yet.
        </p>
      )}

      {!hasRules && (
        <p className="error">
          We have no RBI rule for this problem, bank type and date. Please ask your bank.
        </p>
      )}
      {answer.weak_match && (
        <p className="note">
          These rules are not very close to what you wrote. Check that they fit.
        </p>
      )}
      {answer.notices.map((notice) => (
        <p key={notice} className="note">
          {notice}
        </p>
      ))}
      {answer.compensation && <PossibleAmount compensation={answer.compensation} />}

      {hasRules && (
        <section aria-labelledby="explanation-title">
          <h2 id="explanation-title">Explanation</h2>
          <p>{answer.explanation ?? WHY_NO_EXPLANATION[answer.explanation_status]}</p>
          {answer.explanation && (
            <p className="hint">Written by AI from the rules below. Check the rule itself.</p>
          )}
        </section>
      )}

      <section aria-labelledby="steps-title">
        <h2 id="steps-title">What to do next</h2>
        <ol>
          {answer.next_steps.map((step) => (
            <li key={step}>
              <TextWithLinks text={step} />
            </li>
          ))}
        </ol>
      </section>

      {hasRules && <Rules rules={answer.rules} />}
      {answer.complaint && <Complaint text={answer.complaint} />}

      <button type="button" className="secondary" onClick={onBack}>
        Change my details
      </button>
      <button type="button" className="plain" onClick={onStartAgain}>
        Start again
      </button>
    </div>
  );
}
