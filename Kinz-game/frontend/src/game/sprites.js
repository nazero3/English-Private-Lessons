import { getHero, powerTier } from "../characters.js";

/**
 * Arcade actors for the learning path.
 *
 * drawHero / drawFoe plant the feet on (x, y). Pose is idle, walk, jump,
 * strike, hit, or down. Score selects gear. Facing is 1 (right) or -1.
 * Callers pass time in seconds; frame timing stays in this module.
 *
 * Heroes face the camera: a large head, a smile, and short legs. The last
 * row of every frame is the part that touches the ground. Gear is a short
 * star wand held in the rightmost mitten, so the wand follows that hand.
 */

const OUTLINE = "#4a3428";
const HURT_WHITE = "#f4f7ff";

const SCOUT_PAL = {
  H: "#3cbe62",
  h: "#d4ff8a",
  D: "#1f7a38",
  S: "#ffd2ae",
  Z: "#ff8f92",
  V: "#8fe05a",
  C: "#3faf40",
  P: "#5b82c8",
  B: "#f0b85c",
  b: "#8a5a2a",
  G: "#fff4d4",
  E: "#ffffff",
  e: "#2c241c",
  M: "#ee5a6a",
  L: "#ffe14a",
  K: "#f0a030",
};

const SHELLY_PAL = {
  G: "#c6f57a",
  g: "#f3ffd0",
  S: "#1e8a38",
  D: "#146028",
  Y: "#ffe7a8",
  P: "#ff9ec2",
  F: "#3ec85c",
  f: "#1a6a30",
  E: "#ffffff",
  e: "#1c2a1c",
  A: "#ff5d7a",
  a: "#d4284a",
  M: "#ee5a6a",
  B: "#e8b15a",
  b: "#8a5a2a",
  L: "#ffe14a",
  K: "#f0a030",
};

const FOE_WALK = [
  [
    "...HHHHHHHHHH...",
    "..HHDDDDDDDDHH..",
    "..DDEEEYYEEEDD..",
    "..DDEeEYYEeEDD..",
    "..DDYYYYYYYYDD..",
    ".DDYYYYMMYYYYYD.",
    ".DYYYYYYYYYYYYD.",
    "..DDYYYYYYYYDD..",
    "...DDDDDDDDDD...",
    "....FF....FF....",
    "...FF......FF...",
    "...ff......ff...",
  ],
  [
    "...HHHHHHHHHH...",
    "..HHDDDDDDDDHH..",
    "..DDEEEYYEEEDD..",
    "..DDEeEYYEeEDD..",
    "..DDYYYYYYYYDD..",
    ".DDYYYYMMYYYYYD.",
    ".DYYYYYYYYYYYYD.",
    "..DDYYYYYYYYDD..",
    "...DDDDDDDDDD...",
    ".....FF....FF...",
    ".....FF....FF...",
    ".....ff....ff...",
  ],
];

const FOE_HURT = [
  "...HHHHHHHHHH...",
  "..HHDDDDDDDDHH..",
  "..DDEEEYYEEEDD..",
  "..DDEeEYYEeEDD..",
  "..DDYYYYYYYYDD..",
  ".DDYYYYYeYYYYYD.",
  ".DYYYYYYYYYYYYD.",
  "..DDYYYYYYYYDD..",
  "...DDDDDDDDDD...",
  "....FF....FF....",
  "...FF......FF...",
  "...ff......ff...",
];

const FOE_FRAMES = {
  walk: FOE_WALK.map((frame) => rows(16, frame)),
  hurt: [rows(16, FOE_HURT), rows(16, FOE_HURT)],
};

const FOE_VARIANTS = [
  { H: "#f0c0ff", D: "#b44cff", Y: "#ffe8ff", F: "#d07aff", f: "#7a3aa8", E: "#ffffff", e: "#3a1860", M: "#ff7a9a" },
  { H: "#ffd0d4", D: "#ff6b7a", Y: "#ffe4e8", F: "#ff8a96", f: "#c44858", E: "#ffffff", e: "#6a2030", M: "#ff5d7a" },
  { H: "#c8fff8", D: "#2ec8c0", Y: "#e8fffc", F: "#7ae0d8", f: "#1a8a84", E: "#ffffff", e: "#0c4050", M: "#ff7a9a" },
  { H: "#ffe0a8", D: "#ff9a2a", Y: "#fff0d4", F: "#ffc06a", f: "#d08020", E: "#ffffff", e: "#6a3810", M: "#ff7a9a" },
];

const SCOUT_HEAD = [
  ".....HHHHHH.....",
  "....HHHHHHHH....",
  "...HHhHHHHhHH...",
  "..HHHHHHHHHHHH..",
  "..HHSSSSSSSSHH..",
  ".HHSEEESSEEESHH.",
  ".HHSeEeSSeEeSHH.",
  ".HSZZSMMMMSZZSH.",
  "..HHSSSSSSSSHH..",
];

const SCOUT_HURT_HEAD = [
  ".....HHHHHH.....",
  "....HHHHHHHH....",
  "...HHhHHHHhHH...",
  "..HHHHHHHHHHHH..",
  "..HHSSSSSSSSHH..",
  ".HHSSSeSSSeSSHH.",
  ".HHSZZSSSSZZSHH.",
  ".HHSSSMMeMSSSHH.",
  "..HHSSSSSSSSHH..",
];

const SCOUT_IDLE = [
  ".....SSSSSS.....",
  ".GGSVVVVVVVVSGG.",
  ".GGSVVVCCVVVSGG.",
  "....PPPPPPPP....",
  "...BBB....BBB...",
  "..BBB......BBB..",
  "..bb........bb..",
];

const SCOUT_STRIDE_R = [
  ".....SSSSSS.....",
  ".GGSVVVVVVVVSGG.",
  ".GGSVVVCCVVVSGG.",
  "....PPPPPPPP....",
  "..BBBPPPPPPP....",
  "........BBB.....",
  "........bb......",
];

const SCOUT_STRIDE_L = [
  ".....SSSSSS.....",
  ".GGSVVVVVVVVSGG.",
  ".GGSVVVCCVVVSGG.",
  "....PPPPPPPP....",
  "....PPPPPPPBBB..",
  ".....BBB........",
  "......bb........",
];

const SCOUT_PASS = [
  ".....SSSSSS.....",
  ".GGSVVVVVVVVSGG.",
  ".GGSVVVCCVVVSGG.",
  "....PPPPPPPP....",
  "...BBB....BBB...",
  "..BBB......BBB..",
  "..bb........bb..",
];

const SCOUT_JUMP = [
  "GGS..SSSSSS..SGG",
  ".GGSVVVVVVVVSGG.",
  "...SVVVCCVVVS...",
  "....PPPPPPPP....",
  "...BBB....BBB...",
  "..bb........bb..",
];

const SCOUT_PUNCH = [
  ".....SSSSSS.....",
  "....VVVVVVVVSSGG",
  "...SVVVCCVVVSSG.",
  "....PPPPPPPP....",
  "...BBB....BBB...",
  "..BBB......BBB..",
  "..bb........bb..",
];

const SCOUT_GUARD = [
  ".....SSSSSS.....",
  "GGSSVVVVVVVVSSGG",
  ".GGSVVVCCVVVSGG.",
  "....PPPPPPPP....",
  "...BBB....BBB...",
  "..BBB......BBB..",
  "..bb........bb..",
];

const SCOUT_RECOIL = [
  ".....SSSSSS.....",
  "GGSSVVVVVVVVSSGG",
  ".GGSVVVCCVVVSGG.",
  "....PPPPPPPP....",
  "...BBB....BBB...",
  "..BBB......BBB..",
  "..bb........bb..",
];

const SCOUT_DOWN = [
  "........................",
  ".....HHHHHH.............",
  "....HHHHHHHH............",
  "...HHSSSSSSSSHH.........",
  "..HHSSeSSSeSSHHVVVVV....",
  "..HSZZSMMSSZZSHVVCCVV...",
  "...HHSSSSSSSSHHVVVVBBB..",
  ".............PPPPPPbbb..",
];

const SHELLY_HEAD = [
  ".....SSSSSS.....",
  "....SShSShSS....",
  "...SSDDDDDDSS...",
  "..SSDSSSSSSSDS..",
  "..SSGGGGGGGGSS..",
  ".SSGEEEGGEEEGSS.",
  ".SSGEeEGGeEeGSS.",
  ".SSGPPMMMMMPGSS.",
  "..SSGGGGGGGGSS..",
];

const SHELLY_HURT_HEAD = [
  ".....SSSSSS.....",
  "....SShSShSS....",
  "...SSDDDDDDSS...",
  "..SSDSSSSSSSDS..",
  "..SSGGGGGGGGSS..",
  ".SSGSSeGGSSeGSS.",
  ".SSGPPGGGGPPGSS.",
  ".SSGGGMMeMGGGSS.",
  "..SSGGGGGGGGSS..",
];

const SHELLY_IDLE = [
  "...YYYYYYYYYY...",
  "..GGYYYYYYYYGG..",
  ".GGGYYYYYYYYGGG.",
  "...YYYYYYYYYY...",
  "...FFF....FFF...",
  "..FFF......FFF..",
  "..fff......fff..",
];

const SHELLY_STRIDE_R = [
  "...YYYYYYYYYY...",
  "GGGYYYYYYYYY....",
  ".GGYYYYYYYYYYG..",
  "...YYYYYYYYYY...",
  "..fff....FFF....",
  ".........FFF....",
  ".........fff....",
];

const SHELLY_STRIDE_L = [
  "...YYYYYYYYYY...",
  "....YYYYYYYYYGGG",
  "..GYYYYYYYYYYYGG",
  "...YYYYYYYYYY...",
  "....FFF....fff..",
  "....FFF.........",
  "....fff.........",
];

const SHELLY_PASS = [
  "...YYYYYYYYYY...",
  "..GGYYYYYYYYGG..",
  ".GGGYYYYYYYYGGG.",
  "...YYYYYYYYYY...",
  "...FFF....FFF...",
  "..FFF......FFF..",
  "..fff......fff..",
];

const SHELLY_JUMP = [
  "GGGYYYYYYYYYYGGG",
  ".GGYYYYYYYYYYGG.",
  "...YYYYYYYYYY...",
  "...FFF....FFF...",
  "..fff......fff..",
];

const SHELLY_PUNCH = [
  "...YYYYYYYYYYGGG",
  "..GYYYYYYYYYGGG.",
  "...YYYYYYYYYY...",
  "...FFF....FFF...",
  "..FFF......FFF..",
  "..fff......fff..",
];

const SHELLY_RECOIL = [
  "GGGYYYYYYYYYYGGG",
  ".GGYYYYYYYYYYGG.",
  "...YYYYYYYYYY...",
  "...FFF....FFF...",
  "..FFF......FFF..",
  "..fff......fff..",
];

const SHELLY_DOWN = [
  "........................",
  ".....SSSSSS.............",
  "....SSDDDDSS............",
  "...SSGGGGGGSS...........",
  "..SSGSeGSSeGSSYYYYYY....",
  ".SSGPMMMMMPGSSYYYYFFF...",
  "..SSGGGGGGGGSSYYYFFF....",
  "....YYYYYYYYYY....fff...",
];

const SCOUT = {
  pal: SCOUT_PAL,
  skin: "S",
  anchor: 8,
  clips: {
    idle: pack(SCOUT_HEAD, [SCOUT_IDLE, SCOUT_IDLE], [0, 1]),
    walk: pack(SCOUT_HEAD, [SCOUT_STRIDE_R, SCOUT_PASS, SCOUT_STRIDE_L, SCOUT_PASS], [0, 1, 0, 1]),
    jump: pack(SCOUT_HEAD, [SCOUT_JUMP], [4]),
    strike: pack(SCOUT_HEAD, [SCOUT_PUNCH, SCOUT_GUARD], [0, 0], [1, 0]),
    hit: pack(SCOUT_HURT_HEAD, [SCOUT_RECOIL], [0], [-1]),
    down: [{ rows: rows(24, SCOUT_DOWN), hop: 0, slide: 0, anchor: 12 }],
  },
};

const SHELLY = {
  pal: SHELLY_PAL,
  skin: "G",
  anchor: 8,
  clips: {
    idle: pack(SHELLY_HEAD, [SHELLY_IDLE, SHELLY_IDLE], [0, 1]),
    walk: pack(SHELLY_HEAD, [SHELLY_STRIDE_R, SHELLY_PASS, SHELLY_STRIDE_L, SHELLY_PASS], [0, 1, 0, 1]),
    jump: pack(SHELLY_HEAD, [SHELLY_JUMP], [3]),
    strike: pack(SHELLY_HEAD, [SHELLY_PUNCH, SHELLY_IDLE], [0, 0], [1, 0]),
    hit: pack(SHELLY_HURT_HEAD, [SHELLY_RECOIL], [0], [-1]),
    down: [{ rows: rows(24, SHELLY_DOWN), hop: 0, slide: 0, anchor: 12 }],
  },
};

const ACTORS = { scout: SCOUT, shelly: SHELLY };

const FPS = { idle: 2.4, walk: 10, jump: 1, strike: 9, hit: 14, down: 1 };

export function crispPixelRatio() {
  return Math.min(2, Math.max(1, Math.round(window.devicePixelRatio || 1)));
}

export function drawHero(ctx, opts) {
  const {
    heroId,
    score = 0,
    x,
    y,
    scale = 1,
    pose = "idle",
    time = 0,
    facing = 1,
  } = opts;

  const actor = ACTORS[getHero(heroId).id] || SCOUT;
  const tier = powerTier(score);
  const clip = takeClip(actor, pose, time);
  const pixel = chunk(scale);
  const px = Math.round(x);
  const py = Math.round(y);

  pixelShadow(ctx, px, py, pixel, clip.hop);

  ctx.save();
  ctx.imageSmoothingEnabled = false;
  ctx.translate(px, py);
  ctx.scale(facing * pixel, pixel);
  ctx.translate(clip.slide, -clip.hop);

  if (pose === "walk") speedLines(ctx, time);

  const extras = gear(getHero(heroId).id, tier, pose, clip.index, clip.rows);
  paintSprite(ctx, clip.rows, actor.pal, extras, clip.anchor, {
    flash: clip.flash,
    blink: clip.blink ? actor.skin : null,
  });

  if (pose === "strike" && clip.index === 0) impactStar(ctx, 8, -6);
  ctx.restore();

  if (pose === "walk") dust(ctx, px, py, pixel, time, facing);
}

export function drawFoe(ctx, { x, y, scale = 1, pose = "idle", time = 0, facing = -1, variant = 0 }) {
  const pixel = chunk(scale);
  const px = Math.round(x);
  const py = Math.round(y);
  const hurt = pose === "strike" || pose === "hit";
  const frames = hurt ? FOE_FRAMES.hurt : FOE_FRAMES.walk;
  const index = Math.floor(time * (hurt ? 14 : 6)) % frames.length;
  const hop = hurt ? 0 : [0, 1][index] || 0;
  const slide = hurt ? 1 : 0;
  const pal = FOE_VARIANTS[Math.abs(variant) % FOE_VARIANTS.length];

  pixelShadow(ctx, px, py, pixel, hop);

  ctx.save();
  ctx.imageSmoothingEnabled = false;
  ctx.translate(px, py);
  ctx.scale(facing * pixel, pixel);
  ctx.translate(slide, -hop);
  paintSprite(ctx, frames[index], pal, [], 8, { flash: hurt && index % 2 === 0 });
  if (hurt) impactStar(ctx, 3, -6);
  ctx.restore();
}

function chunk(scale) {
  return Math.max(2, Math.round((scale || 1) * 4.25));
}

function takeClip(actor, pose, time) {
  const clips = actor.clips[pose] || actor.clips.idle;
  const fps = FPS[pose] ?? FPS.idle;
  const index = Math.floor(Math.max(0, time) * fps) % clips.length;
  const clip = clips[index];
  return {
    index,
    rows: clip.rows,
    hop: clip.hop || 0,
    slide: clip.slide || 0,
    anchor: clip.anchor ?? actor.anchor,
    blink: pose === "idle" && index === 1,
    flash: pose === "hit" && Math.floor(time * FPS.hit) % 2 === 0,
  };
}

function gear(heroId, tier, pose, frame, spriteRows) {
  if (pose === "down") return [];
  if (heroId === "shelly") return shellyGear(tier, frame, spriteRows);
  return scoutGear(tier, spriteRows);
}

/** Rightmost mitten at or below yMin. The wand grows from that hand. */
function forwardGlove(spriteRows, mark, yMin) {
  let hand = null;
  for (let y = yMin; y < spriteRows.length; y++) {
    const row = spriteRows[y] || "";
    for (let x = 0; x < row.length; x++) {
      if (row[x] !== mark) continue;
      if (!hand || x > hand[0]) hand = [x, y];
    }
  }
  return hand;
}

function wand(extra, hand, len) {
  if (!hand) return;
  const [hx, hy] = hand;
  for (let i = 1; i <= len; i++) extra.push([hx + i, hy, "B"]);
  const tip = hx + len;
  extra.push([tip, hy - 1, "L"], [tip + 1, hy, "L"], [tip, hy + 1, "L"], [tip, hy, "K"]);
  extra.push([hx + 1, hy + 1, "b"]);
}

function scoutGear(tier, spriteRows) {
  const extra = [];
  if (tier >= 2) extra.push([7, -2, "L"], [6, -1, "K"], [7, -1, "L"], [8, -1, "K"]);
  if (tier >= 1) wand(extra, forwardGlove(spriteRows, "G", 9), tier >= 2 ? 3 : 2);
  return extra;
}

function shellyGear(tier, frame, spriteRows) {
  const extra = [];
  if (tier >= 1) {
    const bob = frame % 2;
    extra.push([7, -2 - bob, "A"], [6, -1, "A"], [8, -1, "A"], [7, -1, "Y"]);
  }
  if (tier >= 2) wand(extra, forwardGlove(spriteRows, "G", 9), 3);
  return extra;
}

function paintSprite(ctx, spriteRows, pal, extras, anchor, { flash = false, blink = null } = {}) {
  const height = spriteRows.length;
  const cells = new Map();

  const put = (x, y, ch) => {
    if (!ch || ch === "." || ch === " ") return;
    let color = pal[ch];
    if (!color) return;
    if (blink && (ch === "E" || ch === "e")) color = pal[blink] || color;
    if (flash) color = HURT_WHITE;
    cells.set(`${x},${y}`, color);
  };

  for (let y = 0; y < height; y++) {
    const row = spriteRows[y];
    for (let x = 0; x < row.length; x++) put(x, y, row[x]);
  }
  for (const [x, y, ch] of extras) put(x, y, ch);

  const filled = [...cells.keys()].map((key) => key.split(",").map(Number));
  const seen = new Set(cells.keys());
  const edge = [];
  for (const [x, y] of filled) {
    for (const [dx, dy] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ]) {
      const id = `${x + dx},${y + dy}`;
      if (seen.has(id)) continue;
      seen.add(id);
      edge.push([x + dx, y + dy]);
    }
  }

  ctx.fillStyle = OUTLINE;
  for (const [x, y] of edge) ctx.fillRect(x - anchor, y - height, 1, 1);
  for (const [x, y] of filled) {
    ctx.fillStyle = cells.get(`${x},${y}`);
    ctx.fillRect(x - anchor, y - height, 1, 1);
  }
}

function pixelShadow(ctx, x, y, pixel, hop) {
  const shrink = Math.min(hop, 4);
  const w = Math.round(pixel * (8 - shrink * 0.35));
  const h = Math.max(2, Math.round(pixel * 0.35));
  ctx.fillStyle = "rgba(30, 16, 0, 0.22)";
  ctx.fillRect(Math.round(x - w / 2), y - h, w, h);
}

function speedLines(ctx, time) {
  const f = Math.floor(time * 8);
  ctx.fillStyle = "#ffffff";
  for (let i = 0; i < 2; i++) {
    const len = 2 + ((f + i) % 2);
    ctx.fillRect(-11 - i * 3 - (f % 2), -6 + i * 2, len, 1);
  }
}

function dust(ctx, x, y, pixel, time, facing) {
  const f = Math.floor(time * 10) % 3;
  ctx.fillStyle = "#f3e2b8";
  const dir = facing >= 0 ? -1 : 1;
  ctx.fillRect(x + dir * pixel * (3 + f * 2), y - pixel, pixel, pixel);
  ctx.fillRect(x + dir * pixel * (5 + f), y - pixel * 2, pixel, pixel);
}

function impactStar(ctx, x, y) {
  ctx.fillStyle = "#ffe14a";
  ctx.fillRect(x, y - 2, 1, 5);
  ctx.fillRect(x - 2, y, 5, 1);
  ctx.fillStyle = "#fffef8";
  ctx.fillRect(x, y, 1, 1);
}

function pack(head, bodies, hops, slides = []) {
  const width = head[0].length;
  return bodies.map((body, i) => ({
    rows: rows(width, [...head, ...body]),
    hop: hops[i] || 0,
    slide: slides[i] || 0,
  }));
}

function rows(width, lines) {
  const bad = [];
  for (const line of lines) {
    if (line.length !== width) bad.push(`Sprite row is ${line.length}, expected ${width}: [${line}]`);
  }
  if (bad.length) throw new Error(bad.join("\n"));
  return lines;
}
