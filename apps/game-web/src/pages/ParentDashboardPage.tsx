import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, messageOf, setChildToken, setParentToken } from "../api/client";
import { CONSENT_TEXT, CONSENT_VERSION } from "../consent";
import type { Child, ChildProgress } from "../api/types";

interface Summary extends ChildProgress {
  child: Child;
}

export default function ParentDashboardPage() {
  const navigate = useNavigate();
  const [children, setChildren] = useState<Child[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    api<Child[]>("/parents/children").then(setChildren).catch((err) => setError(messageOf(err)));
  }, []);
  useEffect(load, [load]);

  function signOut() {
    setParentToken(null);
    setChildToken(null);
    navigate("/");
  }

  async function playAs(child: Child) {
    setError(null);
    try {
      const token = await api<{ access_token: string }>(`/parents/children/${child.id}/play-token`, { method: "POST" });
      setChildToken(token.access_token);
      navigate("/play");
    } catch (err) {
      setError(messageOf(err));
    }
  }

  async function exportChild(child: Child) {
    setError(null);
    try {
      const data = await api<unknown>(`/parents/children/${child.id}/export`);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `lifequest-${child.nickname.replace(/ /g, "-").toLowerCase()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(messageOf(err));
    }
  }

  async function removeChild(child: Child) {
    if (!window.confirm(`Delete ${child.nickname}'s profile and all progress? This cannot be undone.`)) return;
    try {
      await api(`/parents/children/${child.id}`, { method: "DELETE" });
      setNotice(`${child.nickname}'s profile was deleted.`);
      load();
    } catch (err) {
      setError(messageOf(err));
    }
  }

  async function deleteAccount() {
    if (!window.confirm("Delete your parent account and every child profile? This cannot be undone.")) return;
    try {
      await api("/parents/me", { method: "DELETE" });
      signOut();
    } catch (err) {
      setError(messageOf(err));
    }
  }

  return (
    <main className="page">
      <header className="page-head">
        <div>
          <h1>Parent dashboard</h1>
          <p className="muted">Create profiles, set daily play time and review progress.</p>
        </div>
        <button className="btn" onClick={signOut}>Sign out</button>
      </header>
      {error && <div className="alert" role="alert">{error}</div>}
      {notice && <div className="notice" role="status">{notice}</div>}

      <AddChild onAdded={load} onError={setError} />

      {!children ? <p>Loading…</p> : children.length === 0 ? (
        <section className="card"><p>No child profiles yet. Add one above.</p></section>
      ) : (
        <div className="grid">
          {children.map((child) => (
            <ChildCard key={child.id} child={child} onPlay={() => playAs(child)} onExport={() => exportChild(child)}
                       onDelete={() => removeChild(child)} onChanged={load} onError={setError} />
          ))}
        </div>
      )}

      <section className="card danger">
        <h2>Privacy</h2>
        <p className="small">You can export or delete any child's data from their card. Deleting your account removes every child profile.</p>
        <button className="btn btn-danger" onClick={deleteAccount}>Delete my account and all child profiles</button>
      </section>
    </main>
  );
}

function AddChild({ onAdded, onError }: { onAdded: () => void; onError: (m: string | null) => void }) {
  const [nickname, setNickname] = useState("");
  const [age, setAge] = useState(7);
  const [limit, setLimit] = useState(30);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    onError(null);
    try {
      await api("/parents/children", {
        body: { nickname: nickname.trim(), age, daily_limit_minutes: limit, consent_version: CONSENT_VERSION, consent_accepted: consent },
      });
      setNickname("");
      setConsent(false);
      onAdded();
    } catch (err) {
      onError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card">
      <h2>Add a child</h2>
      <p className="small muted">Use a first name or nickname only. Letters and spaces, 2–20 characters.</p>
      <form className="form-grid" onSubmit={submit}>
        <label className="field"><span>Nickname</span>
          <input value={nickname} onChange={(e) => setNickname(e.target.value)} minLength={2} maxLength={40} required /></label>
        <label className="field"><span>Age</span>
          <select value={age} onChange={(e) => setAge(Number(e.target.value))}>
            {Array.from({ length: 11 }, (_, i) => i + 5).map((a) => <option key={a} value={a}>{a}</option>)}
          </select></label>
        <label className="field"><span>Daily play limit (minutes)</span>
          <input type="number" min={10} max={120} value={limit} onChange={(e) => setLimit(Number(e.target.value))} /></label>
        <label className="check field-wide">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
          <span className="small">{CONSENT_TEXT}</span>
        </label>
        <div className="form-actions">
          <button className="btn btn-primary" type="submit" disabled={busy || !nickname.trim() || !consent}>
            {busy ? "Adding…" : "Add child"}
          </button>
        </div>
      </form>
    </section>
  );
}

function ChildCard({ child, onPlay, onExport, onDelete, onChanged, onError }: {
  child: Child; onPlay: () => void; onExport: () => void; onDelete: () => void;
  onChanged: () => void; onError: (m: string | null) => void;
}) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [limit, setLimit] = useState(child.daily_limit_minutes);

  useEffect(() => {
    api<Summary>(`/parents/children/${child.id}/progress`).then(setSummary).catch((err) => onError(messageOf(err)));
  }, [child.id, onError]);

  async function saveLimit() {
    try {
      await api(`/parents/children/${child.id}`, { method: "PATCH", body: { daily_limit_minutes: limit } });
      onChanged();
    } catch (err) {
      onError(messageOf(err));
    }
  }

  return (
    <section className="card child-card">
      <header className="child-head">
        <div>
          <h2>{child.nickname}</h2>
          <p className="muted small">Age {child.age} · {child.daily_limit_minutes} min a day</p>
        </div>
        <button className="btn btn-primary" onClick={onPlay}>Play as {child.nickname}</button>
      </header>
      {summary ? (
        <>
          <div className="stats">
            <span><strong>{summary.adventure.xp}</strong> XP</span>
            <span><strong>{summary.adventure.stars}</strong> stars</span>
            <span><strong>{summary.achievements.length}</strong> achievements</span>
            <span><strong>{summary.quests.filter((q) => q.status === "COMPLETED").length}</strong> quests done</span>
          </div>
          <h3>Learning mastery</h3>
          {summary.mastery.length === 0 ? <p className="muted small">No practice yet.</p> : (
            <ul className="plain">
              {summary.mastery.map((m) => (
                <li key={m.skill}>{m.skill}: {m.accuracy === null ? "–" : `${Math.round(m.accuracy * 100)}%`} ({m.correct}/{m.attempted})</li>
              ))}
            </ul>
          )}
          <h3>Today</h3>
          <p className="small">{summary.today ? `${Math.round(summary.today.used_seconds / 60)} of ${summary.child.daily_limit_minutes} minutes used` : "–"}</p>
        </>
      ) : <p className="muted small">Loading progress…</p>}
      <div className="inline">
        <label className="small">Daily limit
          <input type="number" min={10} max={120} value={limit} onChange={(e) => setLimit(Number(e.target.value))} />
        </label>
        <button className="btn" onClick={saveLimit}>Save limit</button>
      </div>
      <div className="row-actions">
        <button className="btn" onClick={onExport}>Export data</button>
        <button className="btn btn-danger" onClick={onDelete}>Delete profile</button>
      </div>
    </section>
  );
}
