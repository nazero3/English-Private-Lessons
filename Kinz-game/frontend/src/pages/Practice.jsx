import { useState } from "react";

export default function Practice({ practice, busy, error, onSubmit }) {
  const [answers, setAnswers] = useState({});

  function setAnswer(practiceItemId, val) {
    setAnswers((prev) => ({ ...prev, [practiceItemId]: val }));
  }

  function submit() {
    const payload = practice.items.map((pi) => ({
      practice_item_id: pi.practice_item_id,
      item_id: pi.item_id,
      answer: answers[pi.practice_item_id] || "",
    }));
    onSubmit(practice.id, payload);
  }

  const allFilled = practice.items.every((pi) => String(answers[pi.practice_item_id] || "").trim());

  const isRevive = practice.kind === "revive";

  return (
    <section className="cabinet">
      <h2>{isRevive ? "Revive exercise" : "Practice Lab"}</h2>
      <p className="meta">
        {isRevive
          ? "Solve this to earn one soul back and face the foe again."
          : "Train the skills you missed. Clear all to unlock Restart."}
      </p>

      {practice.items.map((pi, idx) => (
        <div key={pi.practice_item_id} style={{ marginBottom: "1.25rem" }}>
          <p className="prompt">
            {idx + 1}. {pi.prompt}
          </p>
          {pi.type === "mcq" && Array.isArray(pi.options) ? (
            <div className="options">
              {pi.options.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  className={`option ${answers[pi.practice_item_id] === opt ? "selected" : ""}`}
                  onClick={() => setAnswer(pi.practice_item_id, opt)}
                >
                  {opt}
                </button>
              ))}
            </div>
          ) : (
            <input
              type="text"
              value={answers[pi.practice_item_id] || ""}
              onChange={(e) => setAnswer(pi.practice_item_id, e.target.value)}
              style={{ letterSpacing: "normal", textTransform: "none", fontFamily: "Cairo, sans-serif" }}
            />
          )}
        </div>
      ))}

      <div className="btn-row">
        <button type="button" className="attack-btn" disabled={busy || !allFilled} onClick={submit}>
          {busy ? "…" : isRevive ? "REGAIN SOUL" : "SUBMIT"}
        </button>
      </div>
      {error ? <p className="error">{error}</p> : null}
    </section>
  );
}
