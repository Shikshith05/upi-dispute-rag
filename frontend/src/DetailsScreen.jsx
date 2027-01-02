import { useState } from "react";
import { getAnswer } from "./api.js";
import { BANK_TYPES, isFailedPayment } from "./choices.js";
import { today } from "./format.js";
import SmsReader from "./SmsReader.jsx";
import { useIsOpen } from "./useIsOpen.js";

// Change the form into the fields that /api/answer expects.
function makeRequest(problem, details) {
  const hasReturnDate = isFailedPayment(problem) && !details.notReturned;
  const hasComplaintDate = problem === "BANK_NOT_RESPONDING" && details.complainedOn;
  return {
    problem,
    bank_type: details.bankType,
    paid_on: details.paidOn,
    returned_on: hasReturnDate ? details.returnedOn : null,
    complained_on: hasComplaintDate ? details.complainedOn : null,
    question: details.question,
    amount: details.amount,
    reference: details.reference,
  };
}

function DateField({ id, label, hint, value, required, onChange }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint && (
        <p className="hint" id={`${id}-hint`}>
          {hint}
        </p>
      )}
      <input
        id={id}
        type="date"
        max={today()}
        value={value}
        required={required}
        aria-describedby={hint ? `${id}-hint` : undefined}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}

export default function DetailsScreen({ problem, details, onChange, onAnswer, onBack }) {
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const isOpen = useIsOpen();

  function fillFromSms({ amount, paid_on, reference }) {
    const changes = { amount, reference };
    if (paid_on !== null) changes.paidOn = paid_on;
    onChange(changes);
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      const answer = await getAnswer(makeRequest(problem, details));
      if (isOpen.current) onAnswer(answer); // after Back, a late answer is ignored
    } catch (problemFound) {
      setError(problemFound.message);
      setIsLoading(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <h1 tabIndex={-1}>Tell us about the payment</h1>

      <div className="field">
        <label htmlFor="bank-type">Type of bank</label>
        <select
          id="bank-type"
          required
          value={details.bankType}
          onChange={(event) => onChange({ bankType: event.target.value })}
        >
          <option value="">Choose one</option>
          {BANK_TYPES.map(({ key, label }) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>
      </div>

      <SmsReader onRead={fillFromSms} />

      <DateField
        id="paid-on"
        label="Payment date"
        value={details.paidOn}
        required
        onChange={(value) => onChange({ paidOn: value })}
      />

      {isFailedPayment(problem) && (
        <label className="check">
          <input
            type="checkbox"
            checked={details.notReturned}
            onChange={(event) => onChange({ notReturned: event.target.checked })}
          />
          My money hasn't come back yet
        </label>
      )}

      {isFailedPayment(problem) && !details.notReturned && (
        <DateField
          id="returned-on"
          label="Date the money came back"
          value={details.returnedOn}
          required
          onChange={(value) => onChange({ returnedOn: value })}
        />
      )}

      {problem === "BANK_NOT_RESPONDING" && (
        <DateField
          id="complained-on"
          label="Date you complained to the RBI Ombudsman (optional)"
          hint="Leave it empty if you have not complained there yet."
          value={details.complainedOn}
          onChange={(value) => onChange({ complainedOn: value })}
        />
      )}

      <div className="field">
        <label htmlFor="question">What happened? (optional)</label>
        <p className="hint" id="question-hint">
          A few words help us find the best rule. Do not write a PIN or OTP.
        </p>
        <textarea
          id="question"
          rows={3}
          maxLength={1000}
          value={details.question}
          aria-describedby="question-hint"
          onChange={(event) => onChange({ question: event.target.value })}
        />
      </div>

      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button type="submit" disabled={isLoading}>
        {isLoading ? "Finding your rule…" : "Show my answer"}
      </button>
      <p role="status" className="hidden">
        {isLoading ? "Finding your rule" : ""}
      </p>
      <button type="button" className="plain" onClick={onBack}>
        Back
      </button>
    </form>
  );
}
