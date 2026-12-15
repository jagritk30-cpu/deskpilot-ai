interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  start(): void;
  stop(): void;
  abort(): void;
  onresult:
    | ((event: {
        results: SpeechRecognitionResultList;
        resultIndex: number;
      }) => void)
    | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
}
type SpeechWindow = Window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};
export type VoiceState =
  | "idle"
  | "listening"
  | "processing"
  | "ready"
  | "error"
  | "denied"
  | "unsupported";
export interface Recording {
  stop(): void;
  dispose(): void;
}
export interface VoiceProvider {
  supported: boolean;
  listen(
    text: (s: string) => void,
    state: (status: VoiceState, message?: string) => void,
  ): Recording;
  speak: (answer: string, done: () => void, error: (s: string) => void) => void;
  stop: () => void;
}

const errors: Record<string, string> = {
  "not-allowed":
    "Microphone access denied. Allow microphone access in Chrome site settings and retry.",
  "service-not-allowed":
    "Speech recognition is blocked. Check browser permissions or contact your administrator.",
  "no-speech": "No speech detected. Please try speaking again.",
  "audio-capture":
    "Microphone unavailable. Check your input device and try again.",
  network:
    "Speech recognition lost its network connection. Your draft is preserved.",
  aborted: "Recording was interrupted. Review your draft or retry.",
  timeout: "Speech recognition timed out. Review your draft or retry.",
};
export const recordingLimitSeconds = 120;
export function browserVoice(
  win: SpeechWindow,
  limitSeconds = recordingLimitSeconds,
): VoiceProvider {
  const Recognition = win.SpeechRecognition || win.webkitSpeechRecognition;
  const synth = win.speechSynthesis;
  return {
    supported: !!Recognition,
    listen(text, state) {
      const inactive = { stop() {}, dispose() {} };
      if (!Recognition) {
        state(
          "unsupported",
          "Voice input unavailable. Try Chrome or type your question.",
        );
        return inactive;
      }
      let r: Recognition;
      try {
        r = new Recognition();
      } catch {
        state(
          "error",
          "Could not initialize speech recognition. Try again or type your question.",
        );
        return inactive;
      }
      r.lang = "en-IN";
      r.continuous = true;
      r.interimResults = true;
      r.maxAlternatives = 1;
      let finished = false,
        stopping = false,
        transcript = "";
      let timer = setTimeout(stop, limitSeconds * 1000);
      function cleanup() {
        finished = true;
        clearTimeout(timer);
        r.onresult = r.onerror = r.onend = null;
      }
      function fail(code: string) {
        if (finished) return;
        cleanup();
        state(
          ["not-allowed", "service-not-allowed"].includes(code)
            ? "denied"
            : "error",
          errors[code] ||
            "Speech recognition failed. Retry or type your question.",
        );
      }
      function dispose() {
        if (finished) return;
        cleanup();
        r.abort();
      }
      function stop() {
        if (finished || stopping) return;
        stopping = true;
        state("processing");
        clearTimeout(timer);
        // Allow a final correction after stop, even at the recording limit.
        timer = setTimeout(() => {
          fail("timeout");
          r.abort();
        }, 5000);
        try {
          r.stop();
        } catch {
          fail("aborted");
          r.abort();
        }
      }
      r.onresult = ({ results }) => {
        if (finished) return;
        // Chrome supplies the whole session, including unchanged final results
        // before resultIndex. Rebuild by slot so interim revisions replace text.
        const next = Array.from(results, (result) =>
          result[0]?.transcript.trim(),
        )
          .filter(Boolean)
          .join(" ")
          .replace(/ +([,.!?])/g, "$1");
        if (next && next !== transcript) {
          transcript = next;
          text(next);
        }
      };
      r.onerror = ({ error }) => fail(error);
      r.onend = () => {
        if (finished) return;
        if (!transcript) return fail("no-speech");
        cleanup();
        state("ready");
      };
      state("listening");
      try {
        r.start();
      } catch (e) {
        fail(
          e instanceof Error && e.name === "NotAllowedError"
            ? "not-allowed"
            : "start",
        );
      }
      return { stop, dispose };
    },
    speak(answer, done, error) {
      if (!synth) {
        error("Audio playback unavailable.");
        done();
        return;
      }
      synth.cancel();
      const speech = new SpeechSynthesisUtterance(answer);
      speech.onend = done;
      speech.onerror = (e) => {
        if (!["canceled", "interrupted"].includes(e.error))
          error("Audio playback failed.");
        done();
      };
      synth.speak(speech);
    },
    stop() {
      synth?.cancel();
    },
  };
}
