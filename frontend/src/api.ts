export type Profile = { id: string; name: string; department: string };
export type Ticket = {
  id: number;
  title: string;
  status: string;
  category: string;
  priority: string;
  created: string;
  description: string;
  events: { event: string; created: string }[];
};
export type Home = {
  profile: Profile;
  mode: string;
  provider: { configured: boolean; model?: string };
  tickets: Ticket[];
  balance: {
    annual: number;
    sick: number;
    annual_remaining: number;
    sick_remaining: number;
  };
};
export type Source = {
  id: string;
  title: string;
  version: string;
  section: string;
  location: string;
  body: string;
  ref: number;
  filename: string;
};
export type Reply = {
  answer: string;
  intent: string;
  tool?: { name: string; ms: number };
  sources: Source[];
  draft?: {
    title: string;
    description: string;
    category: string;
    priority: string;
    token: string;
  };
  evidence?: string;
  provider?: string;
};
export type Turn = {
  question: string;
  response: Reply;
  created: string;
  conversation?: string;
};
export type Thread = { id: string; title: string };
async function request(path: string, body?: unknown) {
  const r = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: {
      "X-Session": sessionStorage.binding || "",
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    if (r.status === 401) {
      sessionStorage.removeItem("binding");
      window.dispatchEvent(new Event("expired"));
    }
    throw new Error(
      (await r.json().catch(() => null))?.detail ||
        "Cannot reach DeskPilot. Please try again.",
    );
  }
  return r;
}
export async function api<T>(path: string, body?: unknown): Promise<T> {
  return (await request(path, body)).json();
}
export async function ask(
  message: string,
  conversation: string | undefined,
  progress: (stage: string) => void,
) {
  const stream = (await request("chat", { message, conversation }))
    .body!.pipeThrough(new TextDecoderStream())
    .getReader();
  let buf = "";
  for (;;) {
    const { value, done } = await stream.read();
    if (done) throw new Error("Connection interrupted. Please retry.");
    buf += value;
    const lines = buf.split("\n");
    buf = lines.pop()!;
    for (const line of lines) {
      const item = JSON.parse(line);
      if (item.error) throw new Error(item.error);
      if (item.response) return item as Turn;
      progress(item.stage);
    }
  }
}
export const stamp = (t: string) =>
  new Date(t).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
