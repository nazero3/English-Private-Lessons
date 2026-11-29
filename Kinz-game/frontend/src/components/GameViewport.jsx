import { useEffect, useRef } from "react";
import { crispPixelRatio, drawFoe, drawHero } from "../game/sprites.js";

/**
 * Real game viewport: requestAnimationFrame loop, parallax world, particles.
 */
export default function GameViewport({
  heroId,
  score = 0,
  phase = "idle",
  pathLength = 8,
  position = 0,
  souls = 3,
  maxSouls = 3,
  height = 280,
  showSouls = true,
  showProgress = true,
  caption = "",
}) {
  const canvasRef = useRef(null);
  const stateRef = useRef({
    heroId,
    score,
    phase,
    pathLength,
    position,
    souls,
    maxSouls,
    caption,
    particles: [],
    camX: 0,
    targetCam: 0,
    heroWorldX: 0,
    time: 0,
    lastPhase: phase,
  });

  // sync react props into mutable render state
  useEffect(() => {
    const s = stateRef.current;
    if (s.phase !== phase && (phase === "strike" || phase === "hit")) {
      burst(s, phase === "strike" ? "#f5c542" : "#ff6b7a", 18);
    }
    if (s.phase === "walk" && phase !== "walk") {
      // keep
    }
    s.heroId = heroId;
    s.score = score;
    s.phase = phase;
    s.pathLength = pathLength;
    s.position = position;
    s.souls = souls;
    s.maxSouls = maxSouls;
    s.caption = caption;
  }, [heroId, score, phase, pathLength, position, souls, maxSouls, caption]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let raf = 0;
    let running = true;
    let last = performance.now();

    const resize = () => {
      const parent = canvas.parentElement;
      const w = Math.min(720, parent?.clientWidth || 360);
      const dpr = crispPixelRatio();
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${w}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const loop = (now) => {
      if (!running) return;
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const s = stateRef.current;
      s.time += dt;
      update(s, dt, canvas.clientWidth);
      paint(ctx, canvas.clientWidth, height, s);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);

    return () => {
      running = false;
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
    };
  }, [height]);

  return (
    <div className="game-viewport">
      <canvas ref={canvasRef} className="game-canvas" />
      <div className="game-hud-overlay" aria-hidden>
        {showSouls ? (
          <div className="hud-hearts">
            {Array.from({ length: maxSouls }, (_, i) => (
              <span key={i} className={`hud-heart ${i < souls ? "on" : "off"}`} />
            ))}
          </div>
        ) : (
          <span />
        )}
        {showProgress ? (
          <div className="hud-chip">
            {Math.min(position + 1, pathLength)}/{pathLength}
          </div>
        ) : (
          <span />
        )}
      </div>
    </div>
  );
}

function burst(s, color, n) {
  for (let i = 0; i < n; i++) {
    s.particles.push({
      x: s.heroWorldX + 40,
      y: 170,
      vx: (Math.random() - 0.3) * 220,
      vy: -Math.random() * 180 - 40,
      life: 0.5 + Math.random() * 0.4,
      max: 0.9,
      color,
      r: 2 + Math.random() * 4,
    });
  }
}

function update(s, dt, width) {
  const spacing = 110;
  const startX = 80;
  s.targetCam = Math.max(0, s.position * spacing - width * 0.28);
  s.camX += (s.targetCam - s.camX) * Math.min(1, dt * 4);

  const targetHero = startX + s.position * spacing;
  if (s.phase === "walk") {
    s.heroWorldX += (targetHero - s.heroWorldX) * Math.min(1, dt * 3.2);
    if (Math.random() < dt * 10) {
      s.particles.push({
        x: s.heroWorldX - 10,
        y: 210,
        vx: -40 - Math.random() * 40,
        vy: -20 - Math.random() * 30,
        life: 0.35,
        max: 0.35,
        color: "rgba(255,255,255,0.5)",
        r: 3,
      });
    }
  } else {
    s.heroWorldX += (targetHero - s.heroWorldX) * Math.min(1, dt * 8);
  }

  for (const p of s.particles) {
    p.life -= dt;
    p.x += p.vx * dt;
    p.y += p.vy * dt;
    p.vy += 420 * dt;
  }
  s.particles = s.particles.filter((p) => p.life > 0);
}

function paint(ctx, w, h, s) {
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, w, h);

  const [sx, sy] = shake(s.phase, s.time);
  ctx.save();
  ctx.translate(sx, sy);

  const cam = Math.round(s.camX);
  const groundY = Math.round(h * 0.78);

  ctx.fillStyle = "#3aa0f0";
  ctx.fillRect(-8, -8, w + 16, h + 16);
  ctx.fillStyle = "#7ec8ff";
  ctx.fillRect(-8, Math.round(h * 0.34), w + 16, groundY);
  sun(ctx, w - 58, 16);

  for (let i = 0; i < 5; i++) {
    const cx = Math.round(((i * 150 - cam * 0.25 + s.time * 18) % (w + 140)) - 50);
    const cy = 52 + (i % 3) * 16;
    cloud(ctx, cx, cy, 22 + (i % 2) * 10);
  }

  mound(ctx, wrap(-cam * 0.35, w + 180) - 20, groundY - 6, 54, "#2f9a48");
  mound(ctx, wrap(140 - cam * 0.45, w + 200), groundY - 4, 40, "#268a3e");
  mound(ctx, wrap(280 - cam * 0.3, w + 220), groundY - 6, 48, "#37a84c");

  ctx.fillStyle = "#3cba4a";
  ctx.fillRect(-8, groundY - 10, w + 16, 10);
  ctx.fillStyle = "#8ae06a";
  const tuft = 10;
  for (let x = -((cam) % tuft); x < w + tuft; x += tuft) {
    ctx.fillRect(x, groundY - 14, 3, 5);
  }
  ctx.fillStyle = "#c4844a";
  ctx.fillRect(-8, groundY, w + 16, h - groundY + 8);
  ctx.fillStyle = "#a86b38";
  const brick = 16;
  for (let x = -(cam % brick); x < w + brick; x += brick) {
    ctx.fillRect(x, groundY, 2, h - groundY + 8);
  }
  ctx.fillStyle = "#e0a060";
  ctx.fillRect(-8, groundY, w + 16, 3);

  const spacing = 110;
  const startX = 80;
  for (let i = 0; i < s.pathLength; i++) {
    const wx = Math.round(startX + i * spacing - cam);
    flag(ctx, wx, groundY, i < s.position, i === s.position);
  }

  if (["fight", "strike", "hit", "down"].includes(s.phase)) {
    const foeX = Math.round(startX + s.position * spacing + 120 - cam);
    drawFoe(ctx, {
      x: foeX,
      y: groundY,
      scale: 1.15,
      pose: s.phase === "strike" ? "strike" : "idle",
      time: s.time,
      facing: -1,
      variant: s.position,
    });
  }

  drawHero(ctx, {
    heroId: s.heroId,
    score: s.score,
    x: Math.round(s.heroWorldX - cam),
    y: groundY,
    scale: 1.5,
    pose: mapPose(s.phase),
    time: s.time,
    facing: 1,
  });

  for (const p of s.particles) {
    ctx.globalAlpha = Math.max(0, p.life / p.max);
    ctx.fillStyle = p.color;
    const r = Math.max(2, Math.round(p.r));
    ctx.fillRect(Math.round(p.x - cam), Math.round(p.y), r, r);
  }
  ctx.globalAlpha = 1;
  ctx.restore();

  if (s.caption) {
    banner(ctx, w, 36, s.caption);
  } else if (s.phase === "walk") {
    banner(ctx, w, 36, "RUNNING…");
  } else if (s.phase === "fight") {
    banner(ctx, w, 36, "FIGHT!", "#ff6b7a");
  } else if (s.phase === "down") {
    banner(ctx, w, 36, "DOWN — REVIVE!", "#ff6b7a");
  }
}

function shake(phase, time) {
  if (phase === "hit") {
    const kick = Math.floor(time * 32) % 2 === 0 ? 3 : -3;
    return [kick, 1];
  }
  if (phase === "strike") {
    return [Math.floor(time * 24) % 2 === 0 ? 2 : 0, 0];
  }
  return [0, 0];
}

function mapPose(phase) {
  if (phase === "walk") return "walk";
  if (phase === "strike") return "strike";
  if (phase === "hurt" || phase === "hit") return "hit";
  if (phase === "down") return "down";
  if (phase === "jump") return "jump";
  return "idle";
}

function sun(ctx, x, y) {
  ctx.fillStyle = "#ffe14a";
  ctx.fillRect(x + 4, y, 12, 20);
  ctx.fillRect(x, y + 4, 20, 12);
  ctx.fillStyle = "#fff6b0";
  ctx.fillRect(x + 6, y + 6, 8, 8);
}

function cloud(ctx, x, y, s) {
  const u = 4;
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(x, y, s, u * 2);
  ctx.fillRect(x + u, y - u, Math.round(s * 0.55), u * 2);
  ctx.fillRect(x + Math.round(s * 0.35), y - u, Math.round(s * 0.5), u * 3);
}

function wrap(n, m) {
  return ((Math.round(n) % m) + m) % m;
}

function mound(ctx, cx, base, radius, color) {
  ctx.fillStyle = color;
  const step = 4;
  for (let dy = 0; dy < radius; dy += step) {
    const rise = radius - dy;
    const half = Math.round(Math.sqrt(Math.max(0, radius * radius - rise * rise)));
    ctx.fillRect(cx - half, base - dy - step, half * 2, step);
  }
}

function flag(ctx, x, y, cleared, current) {
  ctx.fillStyle = "#3f2810";
  ctx.fillRect(x, y - 32, 3, 32);
  ctx.fillStyle = cleared ? "#3ddc97" : current ? "#f5c542" : "#d7c4a2";
  ctx.fillRect(x + 3, y - 30, 14, 10);
  if (current) {
    ctx.fillStyle = "#fff6d0";
    ctx.fillRect(x + 3, y - 30, 14, 2);
  }
}

function banner(ctx, w, y, text, color = "#f5c542") {
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.45)";
  ctx.fillRect(w / 2 - 70, y - 14, 140, 28);
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.strokeRect(w / 2 - 70, y - 14, 140, 28);
  ctx.fillStyle = color;
  ctx.font = "bold 14px Cairo, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, w / 2, y);
  ctx.restore();
}
