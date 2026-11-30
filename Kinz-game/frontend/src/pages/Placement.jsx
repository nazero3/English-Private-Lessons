import { useEffect, useRef, useState } from "react";
import { getHero } from "../characters.js";
import GameViewport from "../components/GameViewport.jsx";

function answerState(answers, id) {
  const saved = answers?.[id];
  if (saved?.choice) return "answered";
  if (saved?.skipped) return "skipped";
  return "open";
}

function sectionGroups(questions) {
  const groups = [];
  for (const question of questions) {
    const last = groups[groups.length - 1];
    if (!last || last.label !== question.section_label) {
      groups.push({ label: question.section_label, questions: [question] });
    } else {
      last.questions.push(question);
    }
  }
  return groups;
}

function stageCaption(phase) {
  if (phase === "walk") return "RUNNING…";
  if (phase === "strike") return "LOCKED IN";
  return "QUESTION";
}

export default function Placement({
  state,
  heroId,
  busy,
  error,
  onSave,
  onChoose,
  onFinish,
  onContinue,
  onExit,
}) {
  const placement = state.placement;
  const questions = placement?.questions || [];
  const answers = placement?.answers || {};
  const hero = getHero(heroId);
  const [index, setIndex] = useState(() => {
    const cursor = placement?.cursor || 0;
    if (!questions.length) return 0;
    return Math.min(Math.max(cursor, 0), questions.length - 1);
  });
  const [pendingId, setPendingId] = useState("");
  const [pendingChoice, setPendingChoice] = useState("");
  const [phase, setPhase] = useState("walk");
  const indexRef = useRef(index);
  indexRef.current = index;

  useEffect(() => {
    if (!questions.length || placement?.report) return undefined;
    setPhase("walk");
    const timer = setTimeout(() => setPhase("fight"), 800);
    return () => clearTimeout(timer);
  }, [index, questions.length, placement?.report]);

  if (placement?.report) {
    return (
      <PlacementResult
        report={placement.report}
        hero={hero}
        busy={busy}
        error={error}
        onContinue={onContinue}
        onExit={onExit}
      />
    );
  }

  if (!placement?.level) {
    return <LevelPick placement={placement} hero={hero} busy={busy} error={error} onChoose={onChoose} />;
  }

  const question = questions[index];
  if (!question) {
    return (
      <section className="cabinet">
        <p>The test could not be loaded.</p>
      </section>
    );
  }

  const last = questions.length - 1;
  const passage = (placement.passages || []).find((item) => item.id === question.passage_id);
  const groups = sectionGroups(questions);
  const currentGroup = groups.find((group) => group.questions.some((item) => item.index === index));
  const selected = pendingId === question.id ? pendingChoice : answers[question.id]?.choice || "";
  const answeredCount = questions.filter((item) => answers[item.id]?.choice).length;
  const skippedCount = questions.filter((item) => answerState(answers, item.id) === "skipped").length;
  const showFight = phase === "fight" || phase === "strike";

  async function choose(letter) {
    const here = index;
    const nextChoice = selected === letter ? "" : letter;
    setPendingId(question.id);
    setPendingChoice(nextChoice);
    setPhase("strike");
    const saved = await onSave({
      item_id: question.id,
      choice: nextChoice || null,
      skipped: false,
      cursor: here,
    });
    setPendingId("");
    setPendingChoice("");
    if (saved && indexRef.current === here) setPhase("fight");
    return saved;
  }

  async function move(dest) {
    const saved = await onSave({ cursor: dest });
    if (saved) setIndex(dest);
  }

  async function skip() {
    const dest = Math.min(index + 1, last);
    const saved = await onSave({
      item_id: question.id,
      choice: null,
      skipped: true,
      cursor: dest,
    });
    if (saved) setIndex(dest);
  }

  function blanks() {
    return questions.filter((item) => !answers[item.id]?.choice).length;
  }

  async function finish() {
    const open = blanks();
    const message =
      open > 0
        ? `${open} question${open === 1 ? "" : "s"} still have no answer. Those will not earn a mark. Finish the test?`
        : "Finish the test and see the mark?";
    if (!window.confirm(message)) return;
    await onFinish();
  }

  return (
    <section className="cabinet game-cabinet placement">
      <div className="game-topbar">
        <div>
          <strong className="hero-name">{hero.name}</strong>
          <span className="meta">
            {" "}
            · {placement.level_code} {placement.level_name}
          </span>
        </div>
        <div className="meta">
          Answered {answeredCount}/{questions.length}
        </div>
      </div>

      <GameViewport
        heroId={hero.id}
        score={answeredCount}
        phase={phase}
        pathLength={questions.length}
        position={index}
        showSouls={false}
        height={260}
        caption={stageCaption(phase)}
      />

      {showFight ? (
        <div className="battle-panel">
          <div className="section-tabs" role="tablist" aria-label="Test sections">
            {groups.map((group) => {
              const active = group === currentGroup;
              return (
                <button
                  key={group.label}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  className={active ? "section-tab active" : "section-tab"}
                  disabled={busy}
                  onClick={() => move(group.questions[0].index)}
                >
                  {group.label}
                </button>
              );
            })}
          </div>

          {currentGroup ? (
            <div className="q-grid" aria-label="Questions in this section">
              {currentGroup.questions.map((item) => {
                const status = answerState(answers, item.id);
                return (
                  <button
                    key={item.id}
                    type="button"
                    className={`q-jump ${status}${item.index === index ? " current" : ""}`}
                    disabled={busy}
                    aria-current={item.index === index ? "true" : undefined}
                    title={status === "skipped" ? "Skipped" : status === "answered" ? "Answered" : "Not answered"}
                    onClick={() => move(item.index)}
                  >
                    {item.number}
                  </button>
                );
              })}
            </div>
          ) : null}

          <p className="meta placement-count">
            {question.section_label} · Question {question.number}
            <span>
              {" "}
              · {index + 1} of {questions.length}
            </span>
            <span> · Skipped {skippedCount}</span>
          </p>

          {passage ? (
            <article className="passage">
              <h3>{passage.title}</h3>
              <p>{passage.text}</p>
            </article>
          ) : null}

          <p className="prompt" id="placement-prompt">
            {question.prompt}
          </p>
          <div className="options battle-options" role="group" aria-labelledby="placement-prompt">
            {question.options.map((option) => (
              <button
                key={option.letter}
                type="button"
                className={selected === option.letter ? "option selected" : "option"}
                aria-pressed={selected === option.letter}
                disabled={busy}
                onClick={() => choose(option.letter)}
              >
                <span className="opt-letter">{option.letter}</span>
                {option.text}
              </button>
            ))}
          </div>

          <div className="btn-row">
            <button type="button" className="secondary" disabled={busy || index === 0} onClick={() => move(index - 1)}>
              Back
            </button>
            <button type="button" className="secondary" disabled={busy} onClick={skip}>
              Skip
            </button>
            {index < last ? (
              <button type="button" disabled={busy} onClick={() => move(index + 1)}>
                Next
              </button>
            ) : (
              <button type="button" disabled={busy} onClick={finish}>
                Finish
              </button>
            )}
          </div>
          {index < last ? (
            <div className="btn-row">
              <button type="button" className="secondary" disabled={busy} onClick={finish}>
                Finish test
              </button>
            </div>
          ) : null}
          <p className="hint">Answers stay hidden until the end. You can go back and change one.</p>
        </div>
      ) : (
        <p className="meta walk-msg">Running to the next flag…</p>
      )}

      {error ? <p className="error">{error}</p> : null}
    </section>
  );
}

function LevelPick({ placement, hero, busy, error, onChoose }) {
  return (
    <section className="cabinet game-cabinet placement">
      <div className="game-topbar">
        <strong className="hero-name">{hero.name}</strong>
        <span className="meta">Choose a path</span>
      </div>
      <GameViewport
        heroId={hero.id}
        score={0}
        phase="idle"
        pathLength={2}
        position={0}
        showSouls={false}
        showProgress={false}
        height={220}
        caption="READY"
      />
      <p className="meta">{placement.intro}</p>
      <div className="level-grid">
        {(placement.levels || []).map((card) => (
          <button
            key={card.id}
            type="button"
            className="level-card"
            disabled={busy}
            onClick={() => onChoose(card.id)}
          >
            <strong>
              {card.code} · {card.name}
            </strong>
            <span>
              {card.questions} questions · {card.pass_mark} to pass
            </span>
            <span className="hint">{card.detail}</span>
          </button>
        ))}
      </div>
      {error ? <p className="error">{error}</p> : null}
    </section>
  );
}

function PlacementResult({ report, hero, busy, error, onContinue, onExit }) {
  return (
    <section className="cabinet game-cabinet placement">
      <div className="game-topbar">
        <strong className="hero-name">{hero.name}</strong>
        <span className="meta">{report.level}</span>
      </div>
      <GameViewport
        heroId={hero.id}
        score={report.passed ? 6 : 0}
        phase="idle"
        pathLength={report.total || 1}
        position={report.passed ? report.total : 0}
        showSouls={false}
        showProgress={false}
        height={220}
        caption={report.passed ? "PATH CLEAR" : "FINISH"}
      />
      <p className="meta">Mark</p>
      <p className="level">
        {report.mark}
        <span className="level-total"> / {report.total}</span>
      </p>
      <p className="meta">{report.percent}%</p>
      <p className="meta">Level</p>
      <p className="level">{report.level_name}</p>
      <p className="cefr">{report.level}</p>
      <p className="meta">{report.summary}</p>
      <ul className="section-marks">
        {report.sections.map((section) => (
          <li key={section.id}>
            <span>{section.label}</span>
            <strong>
              {section.mark} / {section.total}
            </strong>
          </li>
        ))}
      </ul>
      <p className="hint">
        Skipped {report.skipped} · Unanswered {report.unanswered}
      </p>
      {report.mistakes?.length ? (
        <>
          <h3>Mistakes</h3>
          <ul className="mistakes mistake-review">
            {report.mistakes.map((miss) => (
              <li key={miss.number}>
                <div className="meta">
                  {miss.section} · {miss.number}
                </div>
                <div className="mistake-prompt">{miss.prompt}</div>
                <div className="hint">You: {miss.yours}</div>
                <div className="hint">Answer: {miss.answer}</div>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="meta">No mistakes on this path.</p>
      )}
      <div className="btn-row">
        {report.offer_next ? (
          <button type="button" className="attack-btn" disabled={busy} onClick={onContinue}>
            Continue to A2
          </button>
        ) : null}
        <button type="button" className="secondary" onClick={onExit}>
          Exit
        </button>
      </div>
      <p className="hint">Exit, then enter the code again for the next student.</p>
      {error ? <p className="error">{error}</p> : null}
    </section>
  );
}
