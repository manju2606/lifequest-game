import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { api, getChildToken, messageOf, setChildToken } from "../api/client";
import Joystick from "../components/Joystick";
import { CityScene } from "../game/cityScene";
import type { Avatar, AvatarOptions, Location, Outcome, QuestState, SessionStatus, World, ChildProgress } from "../api/types";

const HEARTBEAT_SECONDS = 30;

interface Toast { id: number; text: string; tone: "info" | "good" | "warn" }
interface Reward { title: string; xp: number; stars: number; achievements: string[] }

interface ChildMe { id: string; nickname: string; age: number; avatar: Avatar; daily_limit_minutes: number; today: SessionStatus; lumi: string }

export default function PlayPage() {
  const navigate = useNavigate();
  const hasToken = Boolean(getChildToken());
  const containerRef = useRef<HTMLDivElement>(null);
  const sceneRef = useRef<CityScene | null>(null);
  const toastId = useRef(0);

  const [me, setMe] = useState<ChildMe | null>(null);
  const [locations, setLocations] = useState<Location[]>([]);
  const [worlds, setWorlds] = useState<World[]>([]);
  const [quests, setQuests] = useState<QuestState[]>([]);
  const [progress, setProgress] = useState<ChildProgress | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [locked, setLocked] = useState(false);
  const [nearby, setNearby] = useState<Location | null>(null);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [lumi, setLumi] = useState<string>("");
  const [panel, setPanel] = useState<null | "quests" | "achievements" | "avatar" | { world: string }>(null);
  const [question, setQuestion] = useState<{ questId: string; feedback: string | null; correct: boolean } | null>(null);
  const [reward, setReward] = useState<Reward | null>(null);

  const notify = useCallback((text: string, tone: Toast["tone"] = "info") => {
    const id = ++toastId.current;
    setToasts((t) => [...t.slice(-3), { id, text, tone }]);
    window.setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800);
  }, []);

  const refreshQuests = useCallback(async () => {
    const [q, p] = await Promise.all([api<QuestState[]>("/child/quests"), api<ChildProgress>("/child/progress")]);
    setQuests(q);
    setProgress(p);
  }, []);

  const handleAuthError = useCallback((err: unknown) => {
    const code = err instanceof Error && "code" in err ? (err as { code: string }).code : "";
    if (code === "time_limit_reached") setLocked(true);
    if (code === "unauthenticated") {
      setChildToken(null);
      navigate("/");
      return;
    }
    notify(messageOf(err), "warn");
  }, [navigate, notify]);

  // Initial load
  useEffect(() => {
    if (!hasToken) return;
    Promise.all([
      api<ChildMe>("/child/me"),
      api<{ worlds: World[]; locations: Location[] }>("/child/world"),
      refreshQuests(),
    ])
      .then(([profile, world]) => {
        setMe(profile);
        setRemaining(profile.today.remaining_seconds);
        setLocations(world.locations);
        setWorlds(world.worlds);
        setLumi(profile.lumi);
        if (profile.today.remaining_seconds <= 0) setLocked(true);
      })
      .catch(handleAuthError);
  }, [hasToken, refreshQuests, handleAuthError]);

  // Scene lifecycle
  useEffect(() => {
    if (!containerRef.current || !hasToken) return;
    const scene = new CityScene(containerRef.current, { onNearby: setNearby });
    sceneRef.current = scene;
    return () => { scene.dispose(); sceneRef.current = null; };
  }, [hasToken]);

  useEffect(() => { if (sceneRef.current && locations.length) sceneRef.current.setLocations(locations); }, [locations]);
  useEffect(() => { if (sceneRef.current && me) sceneRef.current.setAvatar(me.avatar); }, [me]);

  // Server-enforced play time: a heartbeat every 30 seconds while playing.
  useEffect(() => {
    if (!me || locked) return;
    const timer = window.setInterval(() => {
      api<SessionStatus>("/child/session/heartbeat", { body: { seconds: HEARTBEAT_SECONDS } })
        .then((s) => setRemaining(s.remaining_seconds))
        .catch((err) => { if (messageOf(err)) handleAuthError(err); });
    }, HEARTBEAT_SECONDS * 1000);
    return () => window.clearInterval(timer);
  }, [me, locked, handleAuthError]);

  const activeQuests = quests.filter((q) => q.status === "ACTIVE");
  const visitingQuest = activeQuests.find((q) => q.current?.type === "visit") ?? null;
  const targetLocation = visitingQuest?.current?.target
    ? locations.find((l) => l.id === visitingQuest.current?.target) ?? null
    : null;

  // Distance and direction to the current visit target, refreshed while playing.
  const [guide, setGuide] = useState<{ name: string; metres: number; angle: number } | null>(null);
  useEffect(() => {
    if (!targetLocation) { setGuide(null); return; }
    const timer = window.setInterval(() => {
      const pose = sceneRef.current?.pose();
      if (!pose) return;
      const dx = targetLocation.x - pose.x;
      const dz = targetLocation.z - pose.z;
      // Forward vector is (-sin yaw, -cos yaw); the angle is measured clockwise from forward.
      const forwardX = -Math.sin(pose.yaw);
      const forwardZ = -Math.cos(pose.yaw);
      const angle = Math.atan2(forwardX * dz - forwardZ * dx, forwardX * dx + forwardZ * dz) * (180 / Math.PI);
      setGuide({ name: targetLocation.name, metres: Math.round(Math.hypot(dx, dz)), angle });
    }, 250);
    return () => window.clearInterval(timer);
  }, [targetLocation?.id]);

  async function act(questId: string, action: Record<string, unknown>): Promise<Outcome | null> {
    try {
      const outcome = await api<Outcome>(`/child/quests/${questId}/actions`, { body: action });
      setLumi(outcome.message);
      if (outcome.completed) {
        const title = quests.find((q) => q.id === questId)?.title ?? "Quest";
        setReward({ title, xp: outcome.rewards?.xp ?? 0, stars: outcome.rewards?.stars ?? 0, achievements: outcome.new_achievements ?? [] });
      } else if (outcome.result !== "not_yet") {
        notify(outcome.message, outcome.result === "incorrect" ? "warn" : "good");
      }
      await refreshQuests();
      return outcome;
    } catch (err) {
      handleAuthError(err);
      return null;
    }
  }

  function interact() {
    if (locked) return;
    if (!nearby) {
      notify("Walk closer to something glowing to explore it.");
      return;
    }
    if (nearby.kind === "portal") {
      setPanel({ world: nearby.world_id ?? "" });
      return;
    }
    if (nearby.kind === "pickup") {
      const collecting = activeQuests.find((q) => q.current?.type === "collect");
      if (collecting) void act(collecting.id, { type: "collect", item: nearby.item });
      else notify("A star coin! Start a quest that collects these to use it.");
      return;
    }
    const visiting = activeQuests.find((q) => q.current?.type === "visit");
    if (visiting) {
      void act(visiting.id, { type: "visit", location: nearby.id });
      return;
    }
    if (visitingQuest) {
      notify(`${nearby.name} is not the next step. Follow the guide to ${targetLocation?.name ?? "the next place"}.`);
      return;
    }
    notify(`${nearby.name}: ${nearby.description}`);
  }

  // Keep the latest interact handler for the E key without rebinding listeners every render.
  const interactRef = useRef(interact);
  interactRef.current = interact;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() === "e") interactRef.current();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  async function accept(questId: string) {
    try {
      await api(`/child/quests/${questId}/accept`, { method: "POST" });
      notify("Quest started! Lumi is here to help.", "good");
      await refreshQuests();
    } catch (err) {
      handleAuthError(err);
    }
  }

  async function askHint(questId: string) {
    try {
      const body = await api<{ hint: string }>(`/child/quests/${questId}/hint`, { method: "POST" });
      setLumi(body.hint);
    } catch (err) {
      handleAuthError(err);
    }
  }

  async function askForHelp() {
    try {
      const body = await api<{ message: string; note: string }>("/child/help", { method: "POST" });
      setLumi(`${body.message} ${body.note}`);
    } catch (err) {
      handleAuthError(err);
    }
  }

  async function submitAnswer(questId: string, choice: number) {
    const outcome = await act(questId, { type: "answer", choice });
    if (!outcome) return;
    setQuestion({ questId, feedback: outcome.message, correct: outcome.result !== "incorrect" });
  }

  function leave() {
    setChildToken(null);
    navigate("/");
  }

  if (!hasToken) return <Navigate to="/" replace />;

  const timeLeftMinutes = remaining === null ? null : Math.ceil(remaining / 60);
  const current = question ? quests.find((q) => q.id === question.questId)?.current : null;

  return (
    <div className="play">
      <div className="scene" ref={containerRef} aria-label="Central City 3D view" />

      <header className="hud">
        <div className="hud-player">
          <strong>{me?.nickname ?? "Loading…"}</strong>
          <span className="small">XP {progress?.adventure.xp ?? 0} · ★ {progress?.adventure.stars ?? 0}</span>
        </div>
        <div className="hud-time" aria-live="polite">
          {timeLeftMinutes === null ? "" : `${timeLeftMinutes} min left today`}
        </div>
        {guide && (
          <div className="hud-guide" aria-live="polite" data-testid="next-step">
            <span className="guide-arrow" style={{ transform: `rotate(${guide.angle}deg)` }} aria-hidden="true">▲</span>
            <span><strong>Next: {guide.name}</strong><br /><span className="small">{guide.metres} m away</span></span>
          </div>
        )}
        <nav className="hud-buttons" aria-label="Game menu">
          <button className="chip-btn" onClick={() => setPanel("quests")}>Quests</button>
          <button className="chip-btn" onClick={() => setPanel("achievements")}>Badges</button>
          <button className="chip-btn" onClick={() => setPanel("avatar")}>Avatar</button>
          <button className="chip-btn" onClick={leave}>Exit</button>
        </nav>
      </header>

      <div className="lumi" role="status" aria-live="polite">
        <div className="lumi-avatar" aria-hidden="true">✦</div>
        <div className="lumi-text">
          <strong>Lumi</strong>
          <p>{lumi || "Hi! I'm Lumi."}</p>
          <div className="row-actions">
            {activeQuests[0] && <button className="chip-btn small-btn" onClick={() => askHint(activeQuests[0].id)}>Hint</button>}
            <button className="chip-btn small-btn" onClick={askForHelp}>I need help</button>
          </div>
        </div>
      </div>

      <div className="toasts" aria-live="polite">
        {toasts.map((t) => <div key={t.id} className={`toast toast-${t.tone}`}>{t.text}</div>)}
      </div>

      <div className="controls">
        <Joystick onMove={(turn, forward) => sceneRef.current?.setInput({ turn, forward })} />
        <div className="action-buttons">
          <button className="action-btn jump" onClick={() => sceneRef.current?.requestJump()} aria-label="Jump">Jump</button>
          <button className="action-btn interact" onClick={interact} aria-label="Interact">
            {nearby ? `Use ${nearby.name}` : "Interact"}
          </button>
        </div>
      </div>

      {panel === "quests" && (
        <Sheet title="Quests" onClose={() => setPanel(null)}>
          {quests.length === 0 && <p>No quests yet for this age.</p>}
          {quests.map((q) => (
            <article key={q.id} className={`quest quest-${q.status.toLowerCase()}`}>
              <div className="quest-head"><strong>{q.title}</strong><span className="badge">{q.status.toLowerCase()}</span></div>
              {q.status === "AVAILABLE" && <button className="btn btn-primary small-btn" onClick={() => accept(q.id)}>Start quest</button>}
              {q.status === "LOCKED" && <p className="small muted">Finish {q.missing_prerequisites.join(", ")} first.</p>}
              {q.status === "ACTIVE" && q.current && (
                <div>
                  <p>{q.current.prompt}</p>
                  {q.current.type === "answer" && (
                    <button className="btn btn-primary small-btn" onClick={() => setQuestion({ questId: q.id, feedback: null, correct: false })}>Answer</button>
                  )}
                  {q.current.type === "collect" && <p className="small">Collected {q.current.collected} of {q.current.needed}.</p>}
                  <button className="btn small-btn" onClick={() => askHint(q.id)}>Hint from Lumi</button>
                </div>
              )}
              {q.status === "COMPLETED" && <p className="small muted">Completed.</p>}
            </article>
          ))}
        </Sheet>
      )}

      {typeof panel === "object" && panel && (
        <Sheet title={worlds.find((w) => w.id === panel.world)?.name ?? "World"} onClose={() => setPanel(null)}>
          <p className="small">{worlds.find((w) => w.id === panel.world)?.description}</p>
          {quests.filter((q) => q.world_id === panel.world).map((q) => (
            <article key={q.id} className="quest">
              <div className="quest-head"><strong>{q.title}</strong><span className="badge">{q.status.toLowerCase()}</span></div>
              {q.status === "AVAILABLE" && <button className="btn btn-primary small-btn" onClick={() => accept(q.id)}>Start quest</button>}
              {q.status === "ACTIVE" && q.current?.type === "answer" && (
                <button className="btn btn-primary small-btn" onClick={() => setQuestion({ questId: q.id, feedback: null, correct: false })}>Answer</button>
              )}
            </article>
          ))}
          {quests.filter((q) => q.world_id === panel.world).length === 0 && <p>No quests here for your age yet.</p>}
        </Sheet>
      )}

      {panel === "achievements" && (
        <Sheet title="Badges" onClose={() => setPanel(null)}>
          {progress && progress.achievements.length === 0 && <p>Finish a quest to earn your first badge.</p>}
          <ul className="plain">
            {progress?.achievements.map((a) => <li key={a.id}><strong>{a.name}</strong> — {a.description}</li>)}
          </ul>
        </Sheet>
      )}

      {panel === "avatar" && me && <AvatarSheet current={me.avatar} onClose={() => setPanel(null)} onSaved={(avatar) => {
        setMe({ ...me, avatar });
        notify("Looking good! Your avatar is saved.", "good");
      }} onError={handleAuthError} />}

      {question && current?.question && (
        <Sheet title="Answer" onClose={() => setQuestion(null)}>
          <p className="question">{current.question.prompt}</p>
          <div className="options">
            {current.question.options.map((option, i) => (
              <button key={option} className="option" disabled={question.feedback !== null && question.correct}
                      onClick={() => submitAnswer(question.questId, i)}>{option}</button>
            ))}
          </div>
          {question.feedback && (
            <div className={`feedback ${question.correct ? "good" : "warn"}`}>
              <p>{question.feedback}</p>
              <button className="btn" onClick={() => setQuestion(null)}>Continue</button>
            </div>
          )}
        </Sheet>
      )}

      {reward && (
        <Sheet title="Quest complete!" onClose={() => setReward(null)}>
          <p><strong>{reward.title}</strong></p>
          <p>+{reward.xp} XP · +{reward.stars} stars</p>
          {reward.achievements.map((a) => <p key={a}>New badge unlocked: {a.replace(/-/g, " ")}</p>)}
          <button className="btn btn-primary" onClick={() => setReward(null)}>Keep exploring</button>
        </Sheet>
      )}

      {locked && (
        <div className="lock" role="alertdialog" aria-modal="true" aria-labelledby="lock-title">
          <div className="lock-card">
            <h2 id="lock-title">Time to rest!</h2>
            <p>Today's play time is finished. Your progress is saved. See you tomorrow!</p>
            <button className="btn btn-primary" onClick={leave}>Back to LifeQuest</button>
          </div>
        </div>
      )}
    </div>
  );
}

function Sheet({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <div className="sheet" role="dialog" aria-modal="true" aria-label={title}>
      <header className="sheet-head">
        <h2>{title}</h2>
        <button className="btn btn-ghost" onClick={onClose} aria-label="Close">✕</button>
      </header>
      <div className="sheet-body">{children}</div>
    </div>
  );
}

function AvatarSheet({ current, onClose, onSaved, onError }: {
  current: Avatar; onClose: () => void; onSaved: (a: Avatar) => void; onError: (err: unknown) => void;
}) {
  const [options, setOptions] = useState<AvatarOptions | null>(null);
  const [avatar, setAvatar] = useState<Avatar>(current);
  useEffect(() => {
    api<AvatarOptions>("/child/avatar-options").then(setOptions).catch(onError);
  }, [onError]);

  if (!options) return <Sheet title="Avatar" onClose={onClose}><p>Loading…</p></Sheet>;

  const field = (key: keyof Avatar, label: string, values: string[]) => (
    <label className="field" key={key}>
      <span>{label}</span>
      <select value={avatar[key]} onChange={(e) => setAvatar({ ...avatar, [key]: e.target.value })}>
        {values.map((v) => <option key={v} value={v}>{v.replace(/-/g, " ")}</option>)}
      </select>
    </label>
  );

  async function save() {
    try {
      const body = await api<{ avatar: Avatar }>("/child/avatar", { method: "PUT", body: avatar });
      onSaved(body.avatar);
      onClose();
    } catch (err) {
      onError(err);
    }
  }

  return (
    <Sheet title="Your avatar" onClose={onClose}>
      <div className="presets">
        {Object.keys(options.presets).map((name) => (
          <button key={name} className="chip-btn" onClick={() => setAvatar(options.presets[name])}>{name}</button>
        ))}
      </div>
      {field("skin", "Skin tone", options.skin)}
      {field("hair", "Hair style", options.hair)}
      {field("hair_colour", "Hair colour", options.hair_colour)}
      <label className="field"><span>Top colour</span>
        <select value={avatar.top} onChange={(e) => setAvatar({ ...avatar, top: e.target.value })}>
          {options.top.map((c) => <option key={c} value={c}>{c}</option>)}
        </select></label>
      {field("bottom", "Bottoms", options.bottom)}
      {field("accessory", "Accessory", options.accessory)}
      <button className="btn btn-primary btn-block" onClick={save}>Save avatar</button>
    </Sheet>
  );
}
