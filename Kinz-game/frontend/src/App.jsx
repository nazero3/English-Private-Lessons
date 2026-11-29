import { useEffect, useMemo, useState } from "react";
import { api, getToken, setToken } from "./api.js";
import { getSavedHeroId, saveHeroId } from "./characters.js";
import Landing from "./pages/Landing.jsx";
import CharacterSelect from "./pages/CharacterSelect.jsx";
import Play from "./pages/Play.jsx";
import Results from "./pages/Results.jsx";
import Practice from "./pages/Practice.jsx";
import Placement from "./pages/Placement.jsx";

function initialScreen() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("code")) return "landing";
  if (getToken()) return "boot";
  return "landing";
}

export default function App() {
  const prefill = useMemo(() => {
    const params = new URLSearchParams(window.location.search);
    return (params.get("code") || "").toUpperCase();
  }, []);

  const [screen, setScreen] = useState(initialScreen);
  const [desk, setDesk] = useState(null);
  const [state, setState] = useState(null);
  const [heroId, setHeroId] = useState(() => getSavedHeroId());
  const [mistakes, setMistakes] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancel = false;
    async function bootDesk() {
      const params = new URLSearchParams(window.location.search);
      const ticket = params.get("door");
      if (ticket) {
        try {
          await api.openDoor(ticket);
          params.delete("door");
          const next = params.toString();
          const path = `${window.location.pathname}${next ? `?${next}` : ""}`;
          window.history.replaceState({}, "", path);
        } catch (e) {
          if (!cancel) setDesk({ required: true, open: false, error: e.message });
          return;
        }
      }
      try {
        const status = await api.desk();
        if (!cancel) setDesk(status);
      } catch (e) {
        if (!cancel) setDesk({ required: true, open: false, error: e.message });
      }
    }
    bootDesk();
    return () => {
      cancel = true;
    };
  }, []);

  function routeFromState(next, extra = {}) {
    setState(next);
    if (next.mode === "placement") {
      if (!getSavedHeroId() && !heroId) {
        setScreen("character");
        return;
      }
      setScreen("placement");
      return;
    }
    if (extra.mistakes) setMistakes(extra.mistakes);

    if (next.run?.status === "downed" || (next.practice?.kind === "revive" && next.practice?.status === "open")) {
      setScreen(next.practice?.status === "open" ? "practice" : "play");
      return;
    }
    if (next.run?.status === "in_progress") {
      // Need a hero before the path
      if (!getSavedHeroId() && !heroId) {
        setScreen("character");
        return;
      }
      setScreen("play");
      return;
    }
    if (next.practice?.status === "open" && next.practice?.kind === "post_run") {
      setScreen("results");
      return;
    }
    if (next.run?.status === "finished") {
      setScreen("results");
      return;
    }
    setScreen("character");
  }

  async function onRedeem(code) {
    setBusy(true);
    setError("");
    try {
      const data = await api.redeem(code.trim().toUpperCase());
      setState(data);
      if (data.mode === "placement") {
        setScreen("character");
        return;
      }
      if (data.run?.status === "downed" && data.practice?.status === "open") {
        setScreen("practice");
      } else if (data.run?.status === "finished") {
        routeFromState(data);
      } else {
        // Always pick / confirm hero before a fresh path feel
        setScreen("character");
      }
    } catch (e) {
      setError(e.message || "Could not open mission");
    } finally {
      setBusy(false);
    }
  }

  function onConfirmHero(id) {
    saveHeroId(id);
    setHeroId(id);
    setScreen(state?.mode === "placement" ? "placement" : "play");
  }

  async function onAnswer(itemId, answer) {
    setBusy(true);
    setError("");
    try {
      const data = await api.answer(itemId, answer);
      if (data.event === "path_cleared") {
        setMistakes(data.mistakes || []);
        routeFromState(data, { mistakes: data.mistakes || [] });
      } else if (data.event === "downed") {
        setState(data);
        setScreen("practice");
      } else {
        setState(data);
        setScreen("play");
      }
      return data;
    } catch (e) {
      setError(e.message || "Attack failed");
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function onSubmitPractice(practiceId, answers) {
    setBusy(true);
    setError("");
    try {
      const data = await api.submitPractice(practiceId, answers);
      if (!data.cleared) {
        setError("Not quite — try again.");
        setState({ ...state, ...data, practice: data.practice });
        return;
      }
      if (data.event === "revived" || data.run?.status === "in_progress") {
        setState(data);
        setScreen("play");
        return;
      }
      setState({ ...state, ...data, practice: data.practice, restart: data.restart });
      setScreen("results");
    } catch (e) {
      setError(e.message || "Practice submit failed");
    } finally {
      setBusy(false);
    }
  }

  async function onRestart() {
    setBusy(true);
    setError("");
    try {
      const data = await api.restart();
      setMistakes([]);
      setState(data);
      setScreen("character");
    } catch (e) {
      setError(e.message || "Restart not allowed yet");
    } finally {
      setBusy(false);
    }
  }

  async function onChooseLevel(level) {
    setBusy(true);
    setError("");
    try {
      const data = await api.choosePlacement(level);
      setState(data);
      setScreen("placement");
    } catch (e) {
      setError(e.message || "Could not open that level");
    } finally {
      setBusy(false);
    }
  }

  async function onContinuePlacement() {
    setBusy(true);
    setError("");
    try {
      const data = await api.continuePlacement();
      setState(data);
      setScreen("placement");
    } catch (e) {
      setError(e.message || "A2 is not open yet");
    } finally {
      setBusy(false);
    }
  }

  async function onSavePlacement(body) {
    setBusy(true);
    setError("");
    try {
      const data = await api.savePlacement(body);
      setState(data);
      return data;
    } catch (e) {
      setError(e.message || "Could not save that answer");
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function onFinishPlacement() {
    setBusy(true);
    setError("");
    try {
      const data = await api.finishPlacement();
      setState(data);
      setScreen("placement");
    } catch (e) {
      setError(e.message || "Could not finish the test");
    } finally {
      setBusy(false);
    }
  }

  function onExit() {
    setToken(null);
    setState(null);
    setMistakes([]);
    setScreen("landing");
  }

  if (!desk) {
    return (
      <div className="shell">
        <header>
          <h1 className="brand">KINZ ARCADE</h1>
        </header>
        <section className="cabinet">
          <p>Opening…</p>
        </section>
      </div>
    );
  }

  if (desk.required && !desk.open) {
    return (
      <div className="shell">
        <header>
          <h1 className="brand">KINZ ARCADE</h1>
          <p className="tagline">Operations desk</p>
        </header>
        <section className="cabinet">
          <h2>Closed</h2>
          <p>Kinz Arcade opens from the Operations account in Kinz Teacher Platform.</p>
          {desk.error ? <p className="error">{desk.error}</p> : null}
        </section>
      </div>
    );
  }

  return (
    <div className="shell">
      <header>
        <h1 className="brand">KINZ ARCADE</h1>
        <p className="tagline">
          {screen === "placement" ? "English placement" : "English path adventure"}
        </p>
      </header>

      {screen === "landing" && (
        <Landing prefill={prefill} busy={busy} error={error} onRedeem={onRedeem} />
      )}

      {screen === "boot" && (
        <div className="cabinet">
          <p>Restoring session…</p>
          <div className="btn-row">
            <button
              type="button"
              onClick={async () => {
                try {
                  const data = await api.state();
                  routeFromState(data);
                } catch {
                  onExit();
                }
              }}
            >
              Continue
            </button>
            <button type="button" className="secondary" onClick={onExit}>
              New code
            </button>
          </div>
        </div>
      )}

      {screen === "character" && state && (
        <CharacterSelect
          mission={state.mission}
          selectedId={heroId}
          onConfirm={onConfirmHero}
          onBack={onExit}
          note={
            state.mode === "placement"
              ? "Your hero runs this path. Answers stay hidden until the end."
              : undefined
          }
        />
      )}

      {screen === "play" && state && (
        <Play
          state={state}
          heroId={heroId || getSavedHeroId() || "scout"}
          busy={busy}
          error={error}
          onAnswer={onAnswer}
        />
      )}

      {screen === "results" && state && (
        <Results
          mission={state.mission}
          run={state.run}
          mistakes={mistakes}
          restart={state.restart}
          practice={state.practice}
          busy={busy}
          error={error}
          onPractice={() => setScreen("practice")}
          onRestart={onRestart}
          onExit={onExit}
        />
      )}

      {screen === "placement" && state?.placement && (
        <Placement
          key={state.run?.id}
          state={state}
          heroId={heroId || getSavedHeroId() || "scout"}
          busy={busy}
          error={error}
          onSave={onSavePlacement}
          onChoose={onChooseLevel}
          onFinish={onFinishPlacement}
          onContinue={onContinuePlacement}
          onExit={onExit}
        />
      )}

      {screen === "practice" && state?.practice && (
        <Practice
          practice={state.practice}
          busy={busy}
          error={error}
          onSubmit={onSubmitPractice}
        />
      )}
    </div>
  );
}
