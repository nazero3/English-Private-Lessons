const TOKEN_KEY = "kinz_arcade_token";
const DOOR_KEY = "kinz_arcade_door";

function apiRoot() {
  return (import.meta.env.BASE_URL || "/").replace(/\/$/, "");
}

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) sessionStorage.setItem(TOKEN_KEY, token);
  else sessionStorage.removeItem(TOKEN_KEY);
}

export function getDoor() {
  return sessionStorage.getItem(DOOR_KEY);
}

export function setDoor(token) {
  if (token) sessionStorage.setItem(DOOR_KEY, token);
  else sessionStorage.removeItem(DOOR_KEY);
}

async function request(path, { method = "GET", body, auth = false } = {}) {
  const headers = { "Content-Type": "application/json" };
  const door = getDoor();
  if (door) headers["X-Arcade-Door"] = door;
  if (auth) {
    const token = getToken();
    if (!token) throw new Error("Missing play session");
    headers.Authorization = `Bearer ${token}`;
  }
  const res = await fetch(`${apiRoot()}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data?.detail?.message || data?.detail || res.statusText;
    const err = new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
    err.status = res.status;
    err.code = data?.detail?.code;
    throw err;
  }
  if (data.token) setToken(data.token);
  return data;
}

export const api = {
  desk: () => request("/play/desk"),
  openDoor: async (ticket) => {
    const data = await request("/play/door", { method: "POST", body: { ticket } });
    setDoor(data.desk_token);
    return data;
  },
  redeem: (code) => request("/play/redeem", { method: "POST", body: { code } }),
  state: () => request("/play/state", { auth: true }),
  answer: (itemId, answer) =>
    request("/play/answer", {
      method: "POST",
      body: { item_id: itemId, answer },
      auth: true,
    }),
  submitRun: (answers) =>
    request("/play/submit-run", { method: "POST", body: { answers }, auth: true }),
  submitPractice: (practiceId, answers) =>
    request(`/play/practice/${practiceId}/submit`, {
      method: "POST",
      body: { answers },
      auth: true,
    }),
  restart: () => request("/play/restart", { method: "POST", auth: true }),
  savePlacement: (body) =>
    request("/play/placement", { method: "POST", body, auth: true }),
  choosePlacement: (level) =>
    request("/play/placement/level", { method: "POST", body: { level }, auth: true }),
  continuePlacement: () => request("/play/placement/next", { method: "POST", auth: true }),
  finishPlacement: () => request("/play/placement/finish", { method: "POST", auth: true }),
};
