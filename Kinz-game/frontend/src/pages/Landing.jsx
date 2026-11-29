import { useState } from "react";

export default function Landing({ prefill, busy, error, onRedeem }) {
  const [code, setCode] = useState(prefill || "");

  return (
    <section className="cabinet">
      <h2>Insert Code</h2>
      <p className="meta">A teacher code opens a mission path or the placement test.</p>
      <label htmlFor="code">Access code</label>
      <input
        id="code"
        type="text"
        autoComplete="off"
        spellCheck={false}
        value={code}
        onChange={(e) => setCode(e.target.value.toUpperCase())}
        placeholder="ABCD234"
        onKeyDown={(e) => {
          if (e.key === "Enter" && code.trim()) onRedeem(code);
        }}
      />
      <div className="btn-row">
        <button
          type="button"
          className="attack-btn"
          disabled={busy || !code.trim()}
          onClick={() => onRedeem(code)}
        >
          {busy ? "LOADING…" : "PRESS START"}
        </button>
      </div>
      {error ? <p className="error">{error}</p> : null}
      <p className="hint" style={{ marginTop: "1rem" }}>
        Demo path: <strong>KINZDEMO</strong>
        <br />
        Placement test: <strong>KINZ-PLACEMENT</strong>
      </p>
    </section>
  );
}
