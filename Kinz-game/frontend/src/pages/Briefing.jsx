export default function Briefing({ mission, run, onStart, onExit }) {
  return (
    <section className="cabinet">
      <h2>Mission briefing</h2>
      <p className="meta">
        {mission.unit_label || "Unit"} · Focus: <strong>{mission.focus}</strong>
        {mission.theme ? ` · ${mission.theme}` : ""}
      </p>
      {mission.student_display_name ? (
        <p className="meta">Courier: {mission.student_display_name}</p>
      ) : null}
      <p>
        Walk the path. Evil spirits block the way — defeat each one by answering correctly. You have{" "}
        <strong>3 souls</strong>. A wrong answer costs a soul. At zero, you fall and must clear a
        revive exercise to stand again.
      </p>
      <p className="meta">Run #{run?.run_number || 1} · Souls: {run?.souls ?? 3}</p>
      <div className="btn-row">
        <button type="button" onClick={onStart}>
          Enter the path
        </button>
        <button type="button" className="secondary" onClick={onExit}>
          Leave
        </button>
      </div>
    </section>
  );
}
