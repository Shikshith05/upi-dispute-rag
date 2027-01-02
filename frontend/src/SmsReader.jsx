import { useState } from "react";
import { readSms } from "./api.js";
import { formatDate, formatRupees } from "./format.js";
import { useIsOpen } from "./useIsOpen.js";

// Say what was found in the SMS, so the user can check it.
function describeResult({ amount, paid_on, reference }) {
  const found = [];
  if (amount !== null) found.push(formatRupees(amount));
  if (paid_on !== null) found.push(formatDate(paid_on));
  if (reference !== null) found.push(`reference ${reference}`);
  if (found.length === 0) {
    return "We found nothing in this SMS. Please fill in the payment date yourself.";
  }
  const reminder = paid_on === null ? "Please fill in the payment date yourself." : "Please check it.";
  return `Found: ${found.join(", ")}. ${reminder}`;
}

export default function SmsReader({ onRead }) {
  const [sms, setSms] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [isReading, setIsReading] = useState(false);
  const isOpen = useIsOpen();

  async function read() {
    setMessage("");
    setError("");
    if (!sms.trim()) {
      setError("Paste the SMS first.");
      return;
    }
    setIsReading(true);
    try {
      const result = await readSms(sms);
      if (!isOpen.current) return; // after Back, a late result is ignored
      if (result.message) {
        setError(result.message); // for example, a refund SMS
        return;
      }
      onRead(result);
      setMessage(describeResult(result));
    } catch (problem) {
      setError(problem.message);
    } finally {
      setIsReading(false);
    }
  }

  return (
    <div className="field">
      <label htmlFor="sms">Bank SMS (optional)</label>
      <p className="hint" id="sms-hint">
        We use it to fill in the payment date. We do not save it.
      </p>
      <textarea
        id="sms"
        rows={3}
        maxLength={2000}
        value={sms}
        aria-describedby="sms-hint"
        onChange={(event) => setSms(event.target.value)}
      />
      <button type="button" className="secondary" onClick={read} disabled={isReading}>
        {isReading ? "Reading…" : "Read SMS"}
      </button>
      <p role="status" className="found">
        {message}
      </p>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </div>
  );
}
