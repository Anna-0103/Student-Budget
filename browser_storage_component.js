// Browser persistence for Student Budget. No external scripts or network requests.
const handledRequests = new WeakMap();
const STORAGE_KEY = "student-budget:budget:v1";

export default function browserStorage({parentElement, data, setStateValue}) {
  if (!data || data.op === "idle" || !data.id) return;
  if (handledRequests.get(parentElement) === data.id) return;
  handledRequests.set(parentElement, data.id);
  const reply = (value) => setStateValue("reply", {id: data.id, op: data.op, ...value});
  try {
    const current = localStorage.getItem(STORAGE_KEY);
    if (data.op === "load") {
      reply({ok: true, raw: current});
      return;
    }
    if (data.op === "save") {
      if (typeof data.payload !== "string") throw new Error("invalid-payload");
      // A repeated request may already have completed before its acknowledgement arrived.
      if (current === data.payload) {
        reply({ok: true});
        return;
      }
      if (current !== data.expected) {
        reply({ok: false, reason: "conflict"});
        return;
      }
      localStorage.setItem(STORAGE_KEY, data.payload);
      if (localStorage.getItem(STORAGE_KEY) !== data.payload) throw new Error("write-failed");
      reply({ok: true});
      return;
    }
    if (data.op === "clear") {
      if (current !== null && current !== data.expected) {
        reply({ok: false, reason: "conflict"});
        return;
      }
      // Never clear unrelated site/browser data.
      localStorage.removeItem(STORAGE_KEY);
      if (localStorage.getItem(STORAGE_KEY) !== null) throw new Error("clear-failed");
      reply({ok: true});
      return;
    }
    reply({ok: false, reason: "unknown-operation"});
  } catch (error) {
    // Do not expose browser details or budget contents in error messages.
    reply({ok: false, reason: error?.name === "QuotaExceededError" ? "quota" : "unavailable"});
  }
}
