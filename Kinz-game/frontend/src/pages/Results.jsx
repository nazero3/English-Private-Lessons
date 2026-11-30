export default function Results({
  mission,
  run,
  mistakes,
  restart,
  practice,
  busy,
  error,
  onPractice,
  onRestart,
  onExit,
}) {
  const needsPractice = practice?.status === "open";
  const canRestart = restart?.allowed;
  const pct = run?.total ? Math.round(((run.score ?? 0) / run.total) * 100) : 0;

  return (
    <section className="cabinet">
      <h2>Stage Clear</h2>
      <p className="meta">
        Score <strong>{run?.score ?? 0}</strong> / {run?.total ?? 0} ({pct}%)
        {mission?.best_score != null ? ` · Best ${Math.round(mission.best_score * 100)}%` : ""}
      </p>
      <div className="stamp">CLEAR</div>

      {mistakes?.length ? (
        <>
          <h3 style={{ marginTop: "1.25rem" }}>Mistakes</h3>
          <ul className="mistakes mistake-review">
            {mistakes.map((m) => (
              <li key={m.item_id}>
                <div className="mistake-prompt">{m.prompt}</div>
                <div className="hint">You: {m.student_answer || "—"}</div>
                <div className="hint">Answer: {m.expected}</div>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="meta" style={{ marginTop: "1rem" }}>
          No mistakes on this path.
        </p>
      )}

      <div className="btn-row">
        {needsPractice ? (
          <button type="button" className="attack-btn" onClick={onPractice}>
            PRACTICE LAB
          </button>
        ) : null}
        <button type="button" className="attack-btn" disabled={busy || !canRestart} onClick={onRestart}>
          {canRestart ? "PLAY AGAIN" : "LOCKED"}
        </button>
        <button type="button" className="secondary" onClick={onExit}>
          Exit
        </button>
      </div>
      {!canRestart && needsPractice ? (
        <p className="hint">Clear Practice Lab to unlock replay.</p>
      ) : null}
      {error ? <p className="error">{error}</p> : null}
    </section>
  );
}
