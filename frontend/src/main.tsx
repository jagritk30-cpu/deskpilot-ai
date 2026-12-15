import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  MessagesSquare,
  Ticket,
  BookOpen,
  ArrowRight,
  Check,
  LogOut,
  CalendarDays,
  Menu,
  X,
  ShieldCheck,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import { Logo, Landscape } from "./Brand";
import { api, type Home } from "./api";
import { Chat } from "./Chat";
import { Dashboard, Tickets, Library } from "./Pages";

const people = [
  ["E102", "Alex Morgan", "Engineering"],
  ["E103", "Priya Shah", "Human Resources"],
  ["E104", "Jordan Lee", "Operations"],
];
const pages = ["Dashboard", "AI assistant", "My tickets", "Policy library"];
const symbols = [LayoutDashboard, MessagesSquare, Ticket, BookOpen];

function Login({
  login,
  error,
  busy,
}: {
  login: (id: string) => void;
  error: string;
  busy: boolean;
}) {
  const [choice, set] = useState(0);
  return (
    <main className="login">
      <section className="scene">
        <Logo />
        <div>
          <h1>
            One place for
            <br />
            HR and IT help.
          </h1>
          <p>Find a policy, check your leave, or get support from DeskPilot.</p>
        </div>
        <Landscape />
      </section>
      <section className="picker">
        <div>
          <div className="mobile">
            <Logo />
          </div>
          <small className="eyebrow">DEMO WORKSPACE</small>
          <h2>Welcome to DeskPilot</h2>
          <p>Select a fictional employee to explore their workspace.</p>
          {people.map(([id, name, dept], i) => (
            <button
              key={id}
              className={"person " + (i === choice ? "chosen" : "")}
              aria-pressed={i === choice}
              onClick={() => set(i)}
            >
              <span className={"avatar a" + i}>
                {name.split(" ").map((n) => n[0])}
              </span>
              <span>
                <strong>{name}</strong>
                <small>
                  {dept} · {id}
                </small>
              </span>
              <span className="radio">
                {i === choice && <Check size={14} />}
              </span>
            </button>
          ))}
          <button
            className="primary w-full mt-5"
            disabled={busy}
            onClick={() => login(people[choice][0])}
          >
            {busy
              ? "Opening workspace…"
              : "Continue as " + people[choice][1].split(" ")[0]}{" "}
            <ArrowRight size={18} />
          </button>
          {error && <p role="alert">{error}</p>}
          <small className="flex items-center justify-center gap-2 mt-5">
            <ShieldCheck size={16} /> Demo access only · No password required
          </small>
        </div>
      </section>
    </main>
  );
}
function App() {
  const [home, setHome] = useState<Home>(),
    [page, setPage] = useState(0),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(!!sessionStorage.binding),
    [menu, setMenu] = useState(false);
  const [seed, setSeed] = useState(""),
    [ticket, setTicket] = useState<number>(),
    [doc, setDoc] = useState("");
  async function refresh() {
    const key = sessionStorage.binding;
    const h = await api<Home>("dashboard");
    if (key === sessionStorage.binding) setHome(h);
  }
  async function login(employee?: string) {
    setError("");
    setBusy(true);
    try {
      if (employee)
        sessionStorage.binding = (
          await api<{ binding: string }>("login", { employee })
        ).binding;
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function reset() {
    sessionStorage.removeItem("binding");
    setHome(undefined);
    setMenu(false);
    setPage(0);
    setSeed("");
    setTicket(undefined);
    setDoc("");
  }
  useEffect(() => {
    if (sessionStorage.binding) void login();
    window.addEventListener("expired", reset);
    return () => window.removeEventListener("expired", reset);
  }, []);
  function go(n: number, q = "", id?: number) {
    setSeed(q);
    setDoc(q);
    setTicket(id);
    setPage(n);
    setMenu(false);
  }
  if (!home) return <Login login={login} error={error} busy={busy} />;
  const { profile, mode } = home;
  return (
    <div className="shell">
      {menu && (
        <button
          className="scrim"
          aria-label="Close menu"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={menu ? "visible" : ""}>
        <div className="flex items-center justify-between">
          <Logo />
          <button
            className="mobile"
            onClick={() => setMenu(false)}
            aria-label="Close navigation"
          >
            <X />
          </button>
        </div>
        <nav>
          <small className="eyebrow">WORKSPACE</small>
          {pages.map((name, i) => {
            const Icon = symbols[i];
            return (
              <button
                key={name}
                className={page === i ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon size={19} />
                {name}
              </button>
            );
          })}
        </nav>
        <div className="mt-auto">
          <div className="mode" title={home.provider.model}>
            <span
              style={{
                backgroundColor: home.provider.configured
                  ? undefined
                  : "#b35a00",
              }}
            />
            {mode === "gemini"
              ? home.provider.configured
                ? "Gemini"
                : "Gemini · Key missing"
              : mode === "extractive"
                ? "Extractive search"
                : mode === "ollama"
                  ? "Ollama"
                  : "OpenAI"}
          </div>
          <div className="profile">
            <span className="avatar">
              {profile.name.split(" ").map((w) => w[0])}
            </span>
            <div>
              <strong>{profile.name}</strong>
              <small>
                {profile.department} · {profile.id}
              </small>
            </div>
            <button
              title="Sign out and switch employee"
              aria-label="Switch employee"
              onClick={async () => {
                try {
                  await api("logout", {});
                } finally {
                  reset();
                }
              }}
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>
      <main className="workspace">
        <header>
          <button
            aria-label="Open navigation"
            className="mobile"
            onClick={() => setMenu(true)}
          >
            <Menu />
          </button>
          <strong>{pages[page]}</strong>
          <div className="flex items-center gap-2 ml-auto text-sm">
            <CalendarDays size={16} />
            {new Date().toLocaleDateString("en-US", {
              weekday: "short",
              month: "short",
              day: "numeric",
              year: "numeric",
            })}
          </div>
        </header>
        {page === 0 ? (
          <Dashboard home={home} go={go} />
        ) : page === 1 ? (
          <Chat seed={seed} refresh={refresh} />
        ) : page === 2 ? (
          <Tickets home={home} initial={ticket} go={go} />
        ) : (
          <Library initial={doc} go={go} />
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
