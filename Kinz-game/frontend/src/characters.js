/** Playable fighters. Gear tier comes from the score, drawn by the arcade sprite module. */

export const HEROES = [
  {
    id: "scout",
    name: "Scout",
    tagline: "Gear up. Clear the path.",
    row: 0,
    accent: "#6f9b4a",
  },
  {
    id: "shelly",
    name: "Shelly",
    tagline: "Shell tough. Word sharp.",
    row: 1,
    accent: "#2f9e4b",
  },
];

const HERO_KEY = "kinz_arcade_hero";

export function getSavedHeroId() {
  return sessionStorage.getItem(HERO_KEY) || null;
}

export function saveHeroId(id) {
  if (id) sessionStorage.setItem(HERO_KEY, id);
  else sessionStorage.removeItem(HERO_KEY);
}

export function getHero(id) {
  return HEROES.find((h) => h.id === id) || HEROES[0];
}

/** Mario-style power tier from enemies defeated this run. */
export function powerTier(score = 0) {
  if (score >= 6) return 2;
  if (score >= 3) return 1;
  return 0;
}

export function tierLabel(tier) {
  return ["Rookie", "Armed", "Legend"][tier] || "Rookie";
}
