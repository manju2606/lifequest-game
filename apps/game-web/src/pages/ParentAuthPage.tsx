import { useState, type FormEvent } from "react";
import { useNavigate, Link } from "react-router-dom";
import { api, messageOf, setParentToken } from "../api/client";
import { CONSENT_VERSION, CONSENT_TEXT } from "../consent";

export default function ParentAuthPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "register") {
        await api("/parents/register", {
          body: { email: email.trim(), password, consent_version: CONSENT_VERSION, consent_accepted: consent },
        });
      }
      const token = await api<{ access_token: string }>("/parents/login", { body: { email: email.trim(), password } });
      setParentToken(token.access_token);
      navigate("/parent/dashboard");
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page center">
      <form className="card auth" onSubmit={submit} noValidate>
        <Link to="/" className="muted small">← LifeQuest</Link>
        <h1>{mode === "login" ? "Parent sign in" : "Create a parent account"}</h1>
        <label className="field"><span>Email</span>
          <input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label className="field"><span>Password {mode === "register" && "(at least 12 characters)"}</span>
          <input type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password}
                 onChange={(e) => setPassword(e.target.value)} required minLength={mode === "register" ? 12 : 1} /></label>
        {mode === "register" && (
          <fieldset className="consent">
            <legend>Consent (version {CONSENT_VERSION})</legend>
            <p className="small">{CONSENT_TEXT}</p>
            <label className="check">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>I am the parent or legal guardian and I agree.</span>
            </label>
          </fieldset>
        )}
        {error && <div className="alert" role="alert">{error}</div>}
        <button className="btn btn-primary btn-block" type="submit"
                disabled={busy || !email || !password || (mode === "register" && !consent)}>
          {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
        </button>
        <button type="button" className="btn btn-ghost btn-block"
                onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}>
          {mode === "login" ? "New here? Create a parent account" : "Already have an account? Sign in"}
        </button>
      </form>
    </main>
  );
}
