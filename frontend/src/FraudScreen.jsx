// Shown before any form, because quick action can stop the money.
export default function FraudScreen({ onNext, onBack }) {
  return (
    <>
      <div role="alert" className="urgent">
        <h1 tabIndex={-1}>Call 1930 and your bank now</h1>
        <p>1930 is the National Cyber Crime Helpline. A quick call can help stop the money.</p>
        <p>For your bank, use the number on your card or its official website.</p>
      </div>
      <a className="button danger" href="tel:1930">
        Call 1930
      </a>
      <button type="button" onClick={onNext}>
        I have called. Show my rights
      </button>
      <button type="button" className="plain" onClick={onBack}>
        Back
      </button>
    </>
  );
}
