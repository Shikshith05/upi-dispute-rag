import { PROBLEMS } from "./choices.js";

export default function ProblemScreen({ onChoose }) {
  return (
    <>
      <h1 tabIndex={-1}>What went wrong?</h1>
      <div className="choices">
        {PROBLEMS.map(({ key, label }) => (
          <button key={key} type="button" className="choice" onClick={() => onChoose(key)}>
            {label}
          </button>
        ))}
      </div>
    </>
  );
}
