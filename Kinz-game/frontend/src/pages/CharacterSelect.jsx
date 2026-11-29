import { useState } from "react";
import { HEROES, getHero, tierLabel } from "../characters.js";
import HeroSprite, { HeroRunway } from "../components/HeroSprite.jsx";

export default function CharacterSelect({ mission, selectedId, onConfirm, onBack, note }) {
  const [pick, setPick] = useState(selectedId || HEROES[0].id);
  const chosen = getHero(pick);

  return (
    <section className="cabinet character-select">
      <h2>Player Select</h2>
      <p className="meta">
        {mission?.unit_label || "Mission"}
        {mission?.theme ? ` · ${mission.theme}` : ""} · {mission?.focus}
      </p>

      <div className="hero-grid">
        {HEROES.map((hero) => {
          const active = pick === hero.id;
          return (
            <div
              key={hero.id}
              role="button"
              tabIndex={0}
              className={`hero-card ${active ? "active" : ""}`}
              style={{ "--hero-accent": hero.accent }}
              onClick={() => setPick(hero.id)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") setPick(hero.id);
              }}
            >
              <HeroRunway heroId={hero.id} score={0} size={118} active={active} />
              <strong className="hero-card-name">{hero.name}</strong>
              <span className="hero-card-tag">{hero.tagline}</span>
              <div className="hero-tier-preview" aria-hidden>
                {[0, 3, 6].map((s) => (
                  <HeroSprite key={s} heroId={hero.id} score={s} size={44} pose="idle" />
                ))}
              </div>
              <span className="hero-tier-labels">
                <span>Rookie</span>
                <span>Armed</span>
                <span>Legend</span>
              </span>
            </div>
          );
        })}
      </div>

      <div className="chosen-banner">
        <HeroSprite heroId={chosen.id} score={0} size={88} pose="walk" interactive />
        <div>
          <strong>{chosen.name}</strong> · starts {tierLabel(0)}
          <div className="hint">{note || "Arcade fighter — runs, jumps, and gears up as you win."}</div>
        </div>
      </div>

      <div className="btn-row">
        <button type="button" className="attack-btn" onClick={() => onConfirm(pick)}>
          START as {chosen.name}
        </button>
        <button type="button" className="secondary" onClick={onBack}>
          Back
        </button>
      </div>
    </section>
  );
}
