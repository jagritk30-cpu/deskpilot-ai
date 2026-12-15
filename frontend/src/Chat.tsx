import { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  BookOpen,
  Check,
  Database,
  History,
  Mic,
  Plus,
  Sparkles,
  Square,
  Volume2,
  X,
} from "lucide-react";
import { api, ask, stamp, type Reply, type Thread, type Turn } from "./api";
import {
  browserVoice,
  recordingLimitSeconds,
  type Recording,
  type VoiceState,
} from "./voice";
const voice = browserVoice(window);
const stages: Record<string, string> = {
  normalize: "Message received",
  identity: "Session verified",
  screen: "Input checked",
  classify: "Request classified",
  search: "Policies searched",
  assess: "Evidence checked",
  compose: "Answer prepared",
  personal: "MCP tool completed",
  refuse: "Access checked",
  draft: "Preview prepared",
};

function Preview({
  draft,
  refresh,
}: {
  draft: NonNullable<Reply["draft"]>;
  refresh: () => Promise<void>;
}) {
  const [result, show] = useState(""),
    [error, fail] = useState(""),
    [busy, set] = useState(false);
  async function decide(action: string) {
    set(true);
    fail("");
    try {
      const reply = await api<Reply>("decision", {
        token: draft.token,
        action,
      });
      show(reply.answer);
      await refresh();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      set(false);
    }
  }
  return (
    <section className="preview">
      <small>
        Ticket preview · {draft.category} · {draft.priority} priority
      </small>
      <strong>{draft.title}</strong>
      <p>{draft.description}</p>
      {result ? (
        <strong role="status" className="flex gap-2">
          <Check size={18} />
          {result}
        </strong>
      ) : (
        <div className="flex gap-5">
          <button
            className="primary"
            disabled={busy}
            onClick={() => decide("confirm")}
          >
            Confirm ticket
          </button>
          <button disabled={busy} onClick={() => decide("cancel")}>
            Cancel
          </button>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
export function Chat({
  seed,
  refresh,
}: {
  seed: string;
  refresh: () => Promise<void>;
}) {
  const [q, edit] = useState(seed),
    [turns, set] = useState<Turn[]>([]),
    [id, select] = useState<string>(),
    [stage, progress] = useState(""),
    [error, fail] = useState(""),
    [threads, history] = useState<Thread[]>([]),
    [list, toggle] = useState(false),
    [status, setStatus] = useState<VoiceState>(
      voice.supported ? "idle" : "unsupported",
    ),
    [remaining, setRemaining] = useState(recordingLimitSeconds),
    [playing, play] = useState(-1);
  const listening = status === "listening",
    active = listening || status === "processing",
    retry = status === "denied" || status === "error",
    tooLong = q.length > 1200;
  const recording = useRef<Recording | null>(null),
    bottom = useRef<HTMLDivElement>(null),
    input = useRef<HTMLTextAreaElement>(null);
  useEffect(
    () => () => {
      voice.stop();
      recording.current?.dispose();
    },
    [],
  );
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [turns, stage]);
  useEffect(() => {
    if (!listening) return;
    const deadline = Date.now() + recordingLimitSeconds * 1000;
    const tick = setInterval(
      () =>
        setRemaining(Math.max(0, Math.ceil((deadline - Date.now()) / 1000))),
      1000,
    );
    return () => clearInterval(tick);
  }, [listening]);
  useEffect(() => {
    const field = input.current;
    if (!field) return;
    if (active) field.scrollTop = field.scrollHeight;
    if (status === "ready") field.focus();
  }, [active, status, q]);
  function clearDraft() {
    edit("");
    fail("");
    setStatus(voice.supported ? "idle" : "unsupported");
  }
  async function send() {
    if (!q.trim() || stage || active || tooLong) return;
    progress("Sending…");
    fail("");
    try {
      const item = await ask(q, id, (s) => progress(stages[s] || s));
      set((old) => [...old, item]);
      select(item.conversation);
      clearDraft();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      progress("");
    }
  }
  async function open(thread?: string) {
    voice.stop();
    play(-1);
    toggle(false);
    fail("");
    progress("Opening conversation…");
    try {
      set(thread ? await api<Turn[]>("conversations/" + thread) : []);
      select(thread);
      clearDraft();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      progress("");
    }
  }
  function record() {
    if (listening) {
      recording.current?.stop();
      return;
    }
    if (active || stage) return;
    voice.stop();
    play(-1);
    toggle(false);
    fail("");
    setRemaining(recordingLimitSeconds);
    edit("");
    let received = false;
    recording.current = voice.listen(
      (t) => {
        received = true;
        edit(t);
      },
      (next, message) => {
        setStatus(next);
        if (message) {
          if (!received) edit(q);
          fail(message);
        }
      },
    );
  }
  function read(i: number) {
    voice.stop();
    if (playing === i) {
      play(-1);
      return;
    }
    play(i);
    voice.speak(
      turns[i].response.answer,
      () => play((n) => (n === i ? -1 : n)),
      fail,
    );
  }
  return (
    <div className="chat">
      <div className="chatbar">
        <button
          disabled={!!stage || active}
          onClick={async () => {
            try {
              history(await api<Thread[]>("conversations"));
              toggle(!list);
            } catch (e) {
              fail((e as Error).message);
            }
          }}
        >
          <History size={17} /> History
        </button>
        <button disabled={!!stage || active} onClick={() => open()}>
          <Plus size={17} /> New conversation
        </button>
        {list && (
          <div className="history panel">
            <div className="flex justify-between p-3">
              <strong>Recent conversations</strong>
              <button aria-label="Close history" onClick={() => toggle(false)}>
                <X size={17} />
              </button>
            </div>
            {threads.length ? (
              threads.map((t) => (
                <button disabled={active} key={t.id} onClick={() => open(t.id)}>
                  {t.title}
                </button>
              ))
            ) : (
              <p className="p-3">No conversations yet.</p>
            )}
          </div>
        )}
      </div>
      <div className="feed">
        <div className="thread">
          {!turns.length && !stage && (
            <div className="empty">
              <span className="star">
                <Sparkles />
              </span>
              <h1>How can I help?</h1>
              <p>Ask about a policy, check your leave, or raise a ticket.</p>
              {[
                "How many leave days do I have left?",
                "What is the work-from-home policy?",
                "My laptop is not connecting to Wi-Fi. Please raise an IT ticket.",
              ].map((s) => (
                <button
                  key={s}
                  disabled={active}
                  onClick={() => {
                    edit(s);
                    input.current?.focus();
                  }}
                >
                  {s}
                  <ArrowUp size={17} />
                </button>
              ))}
            </div>
          )}
          {turns.map(({ question, response: r, created }, i) => (
            <article key={created}>
              <div className="bubble">{question}</div>
              <div className="flex items-center gap-2">
                <Sparkles size={18} color="#078076" />
                <strong>DeskPilot AI</strong>
                <small>{stamp(created)}</small>
              </div>
              <p className="whitespace-pre-line">{r.answer}</p>
              {r.sources.map((s) => (
                <details key={s.id} className="source">
                  <summary>
                    <BookOpen size={16} /> [{s.ref}] {s.title}
                  </summary>
                  <strong>{s.section}</strong>
                  <p>{s.body}</p>
                  <small>
                    {s.filename} · {s.location} · v{s.version}
                  </small>
                </details>
              ))}
              {r.draft && <Preview draft={r.draft} refresh={refresh} />}
              <div className="tools">
                <button
                  aria-label={playing === i ? "Stop playback" : "Play answer"}
                  disabled={active}
                  onClick={() => read(i)}
                >
                  {playing === i ? <Square size={16} /> : <Volume2 size={17} />}{" "}
                  {playing === i ? "Stop" : "Listen"}
                </button>
                {r.tool && (
                  <span>
                    <Database size={14} /> MCP · {r.tool.name} · {r.tool.ms} ms
                  </span>
                )}
                {r.evidence && (
                  <span>
                    {r.provider || "Evidence"} · {r.evidence}
                  </span>
                )}
              </div>
            </article>
          ))}
          {stage && (
            <div className="my-5" role="status">
              {stage}
            </div>
          )}
          <div ref={bottom} />
        </div>
      </div>
      <footer>
        {error && <p role="alert">{error}</p>}
        {tooLong && (
          <p role="alert">
            Shorten your draft by {q.length - 1200} characters to send.
          </p>
        )}
        <div className="composer">
          <textarea
            ref={input}
            aria-label="Message DeskPilot"
            placeholder={
              listening
                ? "Listening…"
                : "Ask DeskPilot anything about HR or IT…"
            }
            value={q}
            maxLength={tooLong ? undefined : 1200}
            readOnly={active}
            disabled={!!stage}
            rows={active || status === "ready" || retry ? 4 : 2}
            onChange={(e) => edit(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing
              ) {
                e.preventDefault();
                void send();
              }
            }}
          />
          <button
            className={listening ? "recording" : ""}
            aria-label={listening ? "Stop recording" : "Start recording"}
            title={listening ? "Stop recording" : "Start a new recording"}
            disabled={!!stage || status === "processing" || !voice.supported}
            onClick={record}
          >
            {listening ? <Square size={18} /> : <Mic size={20} />}
          </button>
          <button
            aria-label="Send message"
            className="primary"
            disabled={!!stage || !q.trim() || active || tooLong}
            onClick={send}
          >
            <ArrowUp size={20} />
          </button>
        </div>
        <div className="voice-controls">
          <small role="status" className={listening ? "recording" : ""}>
            {listening ? (
              <>
                ● Listening · <span aria-live="off">{remaining}s left</span> ·
                Stop to review
              </>
            ) : status === "processing" ? (
              "Finishing transcript…"
            ) : status === "ready" ? (
              "Transcript ready · Edit before sending"
            ) : status === "unsupported" ? (
              "Voice unavailable here. Try Chrome or type your question."
            ) : retry ? (
              "Type or start a new recording."
            ) : (
              "Review voice transcripts before sending. Keep sensitive information private."
            )}
          </small>
          {retry && (
            <button disabled={!!stage} onClick={record}>
              Retry
            </button>
          )}
          {q && !active && (
            <button disabled={!!stage} onClick={clearDraft}>
              Clear draft
            </button>
          )}
        </div>
      </footer>
    </div>
  );
}
