import { afterEach, describe, it, expect, vi } from "vitest";
import { browserVoice } from "../src/voice";
class Recognition {
  static current: Recognition;
  constructor() {
    Recognition.current = this;
  }
  start = vi.fn();
  stop = vi.fn();
  abort = vi.fn();
  onend!: () => void;
  onresult!: (e: { results: { transcript: string }[][] }) => void;
  onerror!: (e: { error: string }) => void;
}
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});
function start(supported = true, seconds = 120) {
  vi.useFakeTimers();
  const text = vi.fn(),
    state = vi.fn();
  const session = browserVoice(
    (supported
      ? { webkitSpeechRecognition: Recognition }
      : {}) as unknown as Window,
    seconds,
  ).listen(text, state);
  const r = Recognition.current;
  function emit(...parts: string[]) {
    r.onresult({
      results: parts.map((t) =>
        Object.assign([{ transcript: t.replace(/~$/, "") }], {
          isFinal: !t.endsWith("~"),
        }),
      ),
    });
  }
  return { text, state, r, emit, ...session };
}
describe("voice", () => {
  it("keeps Hello while Chrome adds another segment", () => {
    const { r, text, state } = start();
    const hello = [{ transcript: "Hello" }];
    r.onresult({ results: [hello] });
    expect(text).toHaveBeenLastCalledWith("Hello");
    r.onresult({ results: [hello, [{ transcript: "my name is Alex" }]] });
    expect(text).toHaveBeenLastCalledWith("Hello my name is Alex");
    expect(state).toHaveBeenLastCalledWith("listening");
  });

  it("uses continuous Indian English with interim hypotheses", () => {
    expect(start().r).toMatchObject({
      continuous: true,
      lang: "en-IN",
      interimResults: true,
      maxAlternatives: 1,
    });
  });
  it("revises interim slots, finalizes once and preserves multiple sentences", () => {
    const { text, emit, r, state } = start();
    emit("Hello", "my knee~");
    expect(text).toHaveBeenLastCalledWith("Hello my knee");
    emit("Hello", " my name is~");
    expect(text).toHaveBeenLastCalledWith("Hello my name is");
    emit("Hello", "my name is Alex.", "I need help.");
    emit("Hello", "my name is Alex.", "I need help.");
    expect(text).toHaveBeenLastCalledWith(
      "Hello my name is Alex. I need help.",
    );
    expect(text).toHaveBeenCalledTimes(3);
    r.onend();
    expect(state).toHaveBeenLastCalledWith("ready");
  });
  it("waits for late finalization after manual stop", () => {
    const { stop, emit, r, text, state } = start();
    emit("My", "leaf~");
    stop();
    stop();
    expect(r.stop).toHaveBeenCalledTimes(1);
    expect(state).toHaveBeenLastCalledWith("processing");
    emit("My", "leave balance");
    r.onend();
    expect(text).toHaveBeenLastCalledWith("My leave balance");
    expect(state).toHaveBeenLastCalledWith("ready");
  });
  it("offers typing without a recognizer", () => {
    expect(start(false).state).toHaveBeenCalledWith(
      "unsupported",
      expect.stringContaining("type"),
    );
  });
  it.each([
    "network",
    "not-allowed",
    "service-not-allowed",
    "no-speech",
    "audio-capture",
    "aborted",
    "timeout",
  ])("preserves the draft on %s", (error) => {
    const { r, emit, state, text } = start();
    emit("My question~");
    const late = r.onend;
    r.onerror({ error });
    late();
    expect(text).toHaveBeenLastCalledWith("My question");
    expect(state).toHaveBeenLastCalledWith(
      error.endsWith("allowed") ? "denied" : "error",
      expect.any(String),
    );
  });
  it("allows more than 15 seconds and flushes before timeout", () => {
    const { r, text, emit, state } = start(true, 30);
    vi.advanceTimersByTime(16000);
    expect(r.stop).not.toHaveBeenCalled();
    emit("leave policy~");
    vi.advanceTimersByTime(14000);
    expect(r.stop).toHaveBeenCalledOnce();
    vi.advanceTimersByTime(5000);
    expect(r.abort).toHaveBeenCalledOnce();
    expect(text).toHaveBeenLastCalledWith("leave policy");
    expect(state).toHaveBeenLastCalledWith(
      "error",
      expect.stringContaining("timed out"),
    );
  });
  it("waits until end to report empty speech", () => {
    const { r, emit, state } = start();
    emit(" ");
    expect(state).toHaveBeenLastCalledWith("listening");
    r.onend();
    expect(state).toHaveBeenLastCalledWith(
      "error",
      expect.stringContaining("No speech"),
    );
  });
  it("detaches listeners and ignores queued callbacks on disposal", () => {
    const { r, dispose, text, state } = start();
    const late = r.onresult;
    dispose();
    dispose();
    late({ results: [[{ transcript: "late" }]] });
    expect(text).not.toHaveBeenCalled();
    expect([r.onresult, r.onend, r.onerror]).toEqual([null, null, null]);
    expect(r.abort).toHaveBeenCalledOnce();
    expect(vi.getTimerCount()).toBe(0);
    expect(state).toHaveBeenCalledTimes(1);
  });
  it.each([
    "I can only access your own employee records.",
    "Contact [redacted]",
  ])("plays only the final answer and can stop and replay %s", (answer) => {
    vi.stubGlobal(
      "SpeechSynthesisUtterance",
      class {
        constructor(public text: string) {}
      },
    );
    const synth = { cancel: vi.fn(), speak: vi.fn() };
    const v = browserVoice({ speechSynthesis: synth } as unknown as Window);
    v.speak(answer, vi.fn(), vi.fn());
    v.stop();
    v.speak(answer, vi.fn(), vi.fn());
    expect(synth.speak).toHaveBeenCalledTimes(2);
    expect(synth.speak.mock.calls[0][0].text).toBe(answer);
    expect(synth.cancel).toHaveBeenCalled();
  });
});
