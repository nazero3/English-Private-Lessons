import { useEffect, useState } from "react";
import { getHero, powerTier, tierLabel } from "../characters.js";
import GameViewport from "../components/GameViewport.jsx";

const ENEMY_NAMES = ["Shade", "Gremlin", "Wisp", "Imp", "Specter", "Blight"];

export default function Play({ state, heroId, busy, error, onAnswer }) {
  const run = state?.run;
  const enemy = state?.enemy;
  const path = state?.path || { length: 0, position: 0 };
  const hero = getHero(heroId);
  const [phase, setPhase] = useState("walk");
  const [value, setValue] = useState("");
  const [feedback, setFeedback] = useState("");

  useEffect(() => {
    if (run?.status === "downed") {
      setPhase("down");
      return;
    }
    if (!enemy) return;
    setPhase("walk");
    setValue("");
    setFeedback("");
    const t = setTimeout(() => setPhase("fight"), 1700);
    return () => clearTimeout(t);
  }, [enemy?.id, run?.cursor, run?.status]);

  if (!run) {
    return (
      <section className="cabinet">
        <p>No path loaded.</p>
      </section>
    );
  }

  const foeName = ENEMY_NAMES[(run.cursor || 0) % ENEMY_NAMES.length];
  const tier = powerTier(run.score || 0);
  const showFight = phase === "fight" || phase === "hurt";

  async function strike() {
    if (!enemy || !String(value).trim() || busy) return;
    setPhase("strike");
    const result = await onAnswer(enemy.id, value);
    if (!result) {
      setPhase("fight");
      return;
    }
    if (result.event === "hit") {
      setPhase("hit");
      setFeedback("You took a hit!");
      setValue("");
      setTimeout(() => setPhase("fight"), 650);
    } else if (result.event === "defeated") {
      setFeedback(`${hero.name} defeated the ${foeName}!`);
    } else if (result.event === "downed") {
      setPhase("down");
      setFeedback("Out of souls — clear the revive exercise.");
    } else if (result.event === "path_cleared") {
      setFeedback("Path cleared!");
    }
  }

  return (
    <section className="cabinet game-cabinet">
      <div className="game-topbar">
        <div>
          <strong className="hero-name">{hero.name}</strong>
          <span className="meta"> · {tierLabel(tier)}</span>
        </div>
        <div className="meta">Score {run.score}/{run.total}</div>
      </div>

      <GameViewport
        heroId={hero.id}
        score={run.score || 0}
        phase={phase}
        pathLength={path.length || run.total || 1}
        position={run.cursor || 0}
        souls={run.souls ?? 3}
        maxSouls={run.max_souls ?? 3}
        height={300}
      />

      {showFight && enemy ? (
        <div className="battle-panel">
          <div className="battle-title">VS {foeName}</div>
          <p className="prompt">{enemy.prompt}</p>

          {enemy.type === "mcq" && Array.isArray(enemy.options) ? (
            <div className="options battle-options">
              {enemy.options.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  className={`option ${value === opt ? "selected" : ""}`}
                  onClick={() => setValue(opt)}
                >
                  {opt}
                </button>
              ))}
            </div>
          ) : (
            <input
              type="text"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder="Type your answer"
              className="battle-input"
              onKeyDown={(e) => {
                if (e.key === "Enter") strike();
              }}
            />
          )}

          <button
            type="button"
            className="attack-btn"
            disabled={busy || !String(value).trim()}
            onClick={strike}
          >
            {busy ? "…" : "ATTACK"}
          </button>
        </div>
      ) : null}

      {phase === "walk" ? <p className="meta walk-msg">Running to the next flag…</p> : null}
      {phase === "down" ? (
        <div className="battle-panel">
          <div className="battle-title">DOWN</div>
          <p>Solve the revive exercise to earn a soul and stand again.</p>
        </div>
      ) : null}

      {feedback ? <p className="feedback-line">{feedback}</p> : null}
      {error ? <p className="error">{error}</p> : null}
    </section>
  );
}
