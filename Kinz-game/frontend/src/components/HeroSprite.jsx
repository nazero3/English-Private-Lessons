import { useEffect, useRef } from "react";
import { crispPixelRatio, drawHero } from "../game/sprites.js";

/** Pixel arcade hero. Same renderer as the game viewport. */
export default function HeroSprite({
  heroId,
  score = 0,
  size = 96,
  pose = "idle",
  className = "",
  interactive = false,
}) {
  const canvasRef = useRef(null);
  const poseRef = useRef(pose);
  const jumpUntilRef = useRef(0);

  useEffect(() => {
    poseRef.current = pose;
  }, [pose]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = crispPixelRatio();
    const w = size;
    const h = size + 24;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingEnabled = false;

    let raf = 0;
    let alive = true;
    const t0 = performance.now();

    const tick = (now) => {
      if (!alive) return;
      const time = (now - t0) / 1000;
      let live = poseRef.current;
      if (jumpUntilRef.current && now < jumpUntilRef.current) live = "jump";
      else if (jumpUntilRef.current && now >= jumpUntilRef.current) jumpUntilRef.current = 0;

      ctx.clearRect(0, 0, w, h);
      const ground = h - 16;
      ctx.fillStyle = "#49b7ff";
      ctx.fillRect(0, 0, w, ground);
      ctx.fillStyle = "#8fd4ff";
      ctx.fillRect(0, Math.round(ground * 0.45), w, ground - Math.round(ground * 0.45));
      ctx.fillStyle = "#3cba4a";
      ctx.fillRect(0, ground - 8, w, 8);
      ctx.fillStyle = "#c4844a";
      ctx.fillRect(0, ground, w, h - ground);

      drawHero(ctx, {
        heroId,
        score,
        x: w / 2,
        y: ground,
        scale: size / 100,
        pose: live,
        time,
        facing: 1,
      });
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    return () => {
      alive = false;
      cancelAnimationFrame(raf);
    };
  }, [heroId, score, size]);

  function jump(e) {
    if (!interactive) return;
    e?.stopPropagation?.();
    jumpUntilRef.current = performance.now() + 480;
  }

  return (
    <canvas
      ref={canvasRef}
      className={`hero-preview ${className}`}
      role={interactive ? "button" : "img"}
      tabIndex={interactive ? 0 : undefined}
      aria-label="Hero preview"
      onClick={jump}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          jump(e);
        }
      }}
    />
  );
}

export function HeroRunway({ heroId, score = 0, size = 120, active = false }) {
  return (
    <div className={`hero-runway ${active ? "is-active" : ""}`}>
      <HeroSprite
        heroId={heroId}
        score={score}
        size={size}
        pose={active ? "walk" : "idle"}
        interactive
      />
      <span className="runway-hint">{active ? "Tap to jump" : "Select"}</span>
    </div>
  );
}
