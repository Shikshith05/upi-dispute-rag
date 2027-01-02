import { useEffect, useRef, useState } from "react";
import AnswerScreen from "./AnswerScreen.jsx";
import DetailsScreen from "./DetailsScreen.jsx";
import FraudScreen from "./FraudScreen.jsx";
import ProblemScreen from "./ProblemScreen.jsx";

const EMPTY_DETAILS = {
  bankType: "",
  paidOn: "",
  notReturned: true,
  returnedOn: "",
  complainedOn: "",
  question: "",
  amount: null,
  reference: null,
};

export default function App() {
  const [screen, setScreen] = useState("problem");
  const [problem, setProblem] = useState(null);
  const [details, setDetails] = useState(EMPTY_DETAILS);
  const [answer, setAnswer] = useState(null);
  const card = useRef(null);
  const isFirstScreen = useRef(true);

  // On each new screen, move the focus to its heading, so screen readers read it.
  useEffect(() => {
    if (isFirstScreen.current) {
      isFirstScreen.current = false;
      return;
    }
    window.scrollTo(0, 0);
    card.current.querySelector("h1").focus({ preventScroll: true });
  }, [screen]);

  function chooseProblem(key) {
    setProblem(key);
    setScreen(key === "FRAUD" ? "fraud" : "details");
  }

  function showAnswer(newAnswer) {
    setAnswer(newAnswer);
    setScreen("answer");
  }

  function startAgain() {
    setProblem(null);
    setDetails(EMPTY_DETAILS);
    setAnswer(null);
    setScreen("problem");
  }

  return (
    <div className="page">
      <header>UPI Problem Helper</header>
      <main className="card" ref={card}>
        {screen === "problem" && <ProblemScreen onChoose={chooseProblem} />}
        {screen === "fraud" && (
          <FraudScreen onNext={() => setScreen("details")} onBack={startAgain} />
        )}
        {screen === "details" && (
          <DetailsScreen
            problem={problem}
            details={details}
            onChange={(changes) => setDetails((old) => ({ ...old, ...changes }))}
            onAnswer={showAnswer}
            onBack={startAgain}
          />
        )}
        {screen === "answer" && (
          <AnswerScreen
            problem={problem}
            answer={answer}
            onBack={() => setScreen("details")}
            onStartAgain={startAgain}
          />
        )}
      </main>
      <footer>
        <p>
          <strong>Never enter a PIN or OTP</strong> here, and never tell them to anyone.
        </p>
        <p>General information, not legal advice.</p>
      </footer>
    </div>
  );
}
