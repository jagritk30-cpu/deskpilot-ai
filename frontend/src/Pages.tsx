import { useState, useEffect, useRef } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronRight,
  HeartPulse,
  Palmtree,
  Ticket as TicketIcon,
  Sparkles,
  Plus,
  X,
  Search,
  House,
  Laptop,
  ShieldCheck,
  Clock3,
} from "lucide-react";
import { api, stamp, type Home, type Ticket, type Source } from "./api";
import { Landscape } from "./Brand";
type Go = (page: number, q?: string, id?: number) => void;
const links = [
  ["annual-leave", "Annual leave"],
  ["work-from-home", "Work from home"],
  ["equipment", "IT equipment"],
  ["password", "Password security"],
];
const icons = [Palmtree, House, Laptop, ShieldCheck];
function TicketRows({
  tickets,
  select,
}: {
  tickets: Ticket[];
  select: (id: number) => void;
}) {
  return tickets.length ? (
    <>
      {tickets.map((t) => (
        <button className="ticket" key={t.id} onClick={() => select(t.id)}>
          <span className={"ticketicon " + t.category}>{t.category}</span>
          <span className="min-w-0">
            <strong className="truncate block">{t.title}</strong>
            <small>
              #{t.id} · {stamp(t.created)}
            </small>
          </span>
          <span className={"status " + t.status.split(" ")[0]}>{t.status}</span>
          <ChevronRight size={16} />
        </button>
      ))}
    </>
  ) : (
    <p className="p-6">No tickets here yet.</p>
  );
}
export function Dashboard({ home, go }: { home: Home; go: Go }) {
  const { profile, balance: b, tickets } = home;
  const open = tickets.filter((t) => t.status !== "Resolved").length;
  const stats = [
    {
      title: "Annual leave",
      n: b.annual_remaining,
      max: b.annual,
      icon: Palmtree,
    },
    { title: "Sick leave", n: b.sick_remaining, max: b.sick, icon: HeartPulse },
    { title: "Open tickets", n: open, max: 0, icon: TicketIcon },
  ];
  return (
    <div className="content">
      <section className="hero">
        <Landscape />
        <div className="relative">
          <h1>Welcome back, {profile.name.split(" ")[0]}</h1>
          <p>How can I help you today?</p>
          <button className="primary" onClick={() => go(1)}>
            <Sparkles size={18} /> Ask DeskPilot{" "}
            <ArrowRight className="ml-3" size={17} />
          </button>
        </div>
      </section>
      <section className="stats">
        {stats.map(({ icon: Icon, title, n, max }, i) => (
          <button
            className={"panel stat color" + i}
            key={title}
            onClick={() => (i === 2 ? go(2) : go(1, "Show my leave balance"))}
          >
            <div className="flex items-center gap-3">
              <span className="tile">
                <Icon size={20} />
              </span>
              <strong>{title}</strong>
              <ArrowUpRight className="ml-auto" size={17} />
            </div>
            <div className="num">
              {n}{" "}
              <small>
                {max ? "of " + max + " days left" : "awaiting resolution"}
              </small>
            </div>
            {max ? (
              <div className="bar">
                <div style={{ width: (100 * n) / max + "%" }} />
              </div>
            ) : (
              <div className="inline-link">
                View tickets <ArrowRight size={14} />
              </div>
            )}
          </button>
        ))}
      </section>
      <div className="columns">
        <section className="panel">
          <div className="panhead">
            <h3>Recent tickets</h3>
            <button className="inline-link" onClick={() => go(2)}>
              View all <ArrowRight size={15} />
            </button>
          </div>
          <TicketRows
            tickets={tickets.slice(0, 4)}
            select={(id) => go(2, "", id)}
          />
        </section>
        <section className="panel">
          <div className="panhead">
            <h3>Quick policies</h3>
            <BookOpen size={18} />
          </div>
          {links.map(([id, title], i) => {
            const Icon = icons[i];
            return (
              <button className="policyLink" key={id} onClick={() => go(3, id)}>
                <Icon size={18} />
                {title}
                <ChevronRight size={16} className="ml-auto" />
              </button>
            );
          })}
          <button className="inline-link see" onClick={() => go(3)}>
            Browse all policies <ArrowRight size={15} />
          </button>
        </section>
      </div>
      <section className="suggest">
        <h3>Ask DeskPilot</h3>
        <div className="flex flex-wrap gap-2">
          {[
            "Show my recent leave history",
            "How do I reset my password?",
            "How do I request a laptop?",
          ].map((q) => (
            <button key={q} onClick={() => go(1, q)}>
              {q} <ArrowUpRight size={15} />
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
export function Tickets({
  home,
  initial,
  go,
}: {
  home: Home;
  initial?: number;
  go: Go;
}) {
  const [selected, set] = useState(initial),
    [ticket, show] = useState<Ticket>(),
    [filter, change] = useState("All"),
    [error, fail] = useState("");
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    let active = true;
    if (selected) {
      fail("");
      api<Ticket>("tickets/" + selected)
        .then((t) => {
          if (active) {
            show(t);
            ref.current?.showModal();
          }
        })
        .catch((e) => fail(e.message));
    }
    return () => {
      active = false;
    };
  }, [selected]);
  return (
    <div className="content">
      <div className="flex justify-between items-center gap-2">
        <h1>My tickets</h1>
        <button
          className="primary"
          onClick={() => go(1, "Please create a ticket for ")}
        >
          <Plus size={18} /> New ticket
        </button>
      </div>
      <div className="tabs">
        {["All", "Open", "In progress", "Resolved"].map((f) => (
          <button key={f} aria-pressed={f === filter} onClick={() => change(f)}>
            {f}
          </button>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      <section className="panel">
        <TicketRows
          tickets={home.tickets.filter(
            (t) => filter === "All" || t.status === filter,
          )}
          select={set}
        />
      </section>
      <dialog ref={ref} onClose={() => set(undefined)}>
        {ticket && (
          <>
            <div className="flex justify-between items-center">
              <small>
                #{ticket.id} · {ticket.category} · {ticket.priority} priority
              </small>
              <button
                aria-label="Close details"
                onClick={() => ref.current?.close()}
              >
                <X size={20} />
              </button>
            </div>
            <h2>{ticket.title}</h2>
            <p>{ticket.description}</p>
            <strong>Current status · {ticket.status}</strong>
            <h3 className="mt-7">Activity</h3>
            {ticket.events.map((e) => (
              <p key={e.created} className="flex gap-2 items-center">
                <Clock3 size={15} />
                {e.event} · {stamp(e.created)}
              </p>
            ))}
          </>
        )}
      </dialog>
    </div>
  );
}
export function Library({ initial, go }: { initial: string; go: Go }) {
  const [items, set] = useState<Source[]>([]),
    [q, change] = useState(""),
    [error, fail] = useState("");
  useEffect(() => {
    api<Source[]>("policies")
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  const ids = [...new Set(items.map((item) => item.id))].sort((a, b) =>
    a === initial ? -1 : b === initial ? 1 : 0,
  );
  return (
    <div className="content library">
      <h1>Policy library</h1>
      <p>Fictional HR and IT policies for this demo workspace.</p>
      <label className="input">
        <Search size={18} />
        <input
          aria-label="Search policies"
          placeholder="Search policies"
          value={q}
          onChange={(e) => change(e.target.value)}
        />
      </label>
      {!items.length && <p>{error || "Loading policies…"}</p>}
      {items.length > 0 &&
        !items.some((s) =>
          (s.title + s.body).toLowerCase().includes(q.toLowerCase()),
        ) && <p>No matching policies.</p>}
      {ids.map((id) => {
        const sections = items.filter((s) => s.id === id),
          title = sections[0].title;
        return (
          sections.some((s) =>
            (title + s.body).toLowerCase().includes(q.toLowerCase()),
          ) && (
            <details className="panel" key={id} open={initial === id}>
              <summary>{title}</summary>
              {sections.map((s) => (
                <div key={s.location + s.body}>
                  <strong>{s.section}</strong>
                  <p>{s.body}</p>
                </div>
              ))}
              <button
                className="inline-link"
                onClick={() => go(1, "What is the " + title + "?")}
              >
                Ask DeskPilot <ArrowRight size={16} />
              </button>
            </details>
          )
        );
      })}
    </div>
  );
}
