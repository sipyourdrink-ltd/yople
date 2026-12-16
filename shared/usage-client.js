import { approvedUsage, browserUsage, excludedAgent } from "./usage-policy.js";

const key = "yople.usage.v1";
// Only absence and the documented off value permit optional reporting.
const dnt = value => value != null && value !== "0";
const gpc = value => value != null && value !== false;

// No request model, document, URL or saved workspace is passed to report().
export function createUsage(view, surfaces = approvedUsage) {
  const origin = view.location.origin;
  const allowed = new Set([...browserUsage].filter(([,rule]) =>
    surfaces.includes(rule.surface) && rule.origins.includes(origin)).map(([name]) => name));
  let unavailable = false;
  function blocked() {
    const n = view.navigator;
    return !allowed.size || unavailable || gpc(n.globalPrivacyControl) ||
      [n.doNotTrack, n.msDoNotTrack, view.doNotTrack].some(dnt) ||
      n.webdriver || excludedAgent(n.userAgent) || view.document.prerendering;
  }
  function consented() {
    try {
      if (blocked()) return false;
      const store = view.localStorage;
      if (store.getItem(key) !== "yes") return false;
      // A stale choice may still be readable after storage becomes read-only.
      // Probe a separate key to avoid overwriting a concurrent withdrawal.
      const probe = key + ".check";
      store.removeItem(probe);
      if (store.getItem(probe) !== null) throw Error("Preference storage unavailable");
      store.setItem(probe, "1");
      const stored = store.getItem(probe) === "1";
      store.removeItem(probe);
      if (!stored || store.getItem(probe) !== null) throw Error("Preference storage unavailable");
      return store.getItem(key) === "yes";
    } catch {
      unavailable = true;
      return false;
    }
  }
  function choose(yes) {
    try {
      if (!allowed.size || (yes && blocked())) return false;
      const store = view.localStorage;
      // Remove any old permission first, even if saving the new choice fails.
      store.removeItem(key);
      if (store.getItem(key) !== null) throw Error("Preference storage unavailable");
      const choice = yes ? "yes" : "no";
      store.setItem(key, choice);
      if (store.getItem(key) !== choice) throw Error("Preference storage unavailable");
      return consented();
    } catch {
      unavailable = true;
      return false;
    }
  }
  async function report(event) {
    if (!allowed.has(event) || !consented()) return false;
    try {
      const response = await view.fetch("/__usage", {
        method:"POST", mode:"same-origin", credentials:"omit", referrerPolicy:"no-referrer",
        redirect:"error", cache:"no-store", keepalive:true,
        headers:{"Content-Type":"application/json"}, body:JSON.stringify({version:1,event})
      });
      return response.status === 204;
    } catch {
      return false;
    }
  }
  function mount() {
    if (!allowed.size) return;
    const doc = view.document;
    const slot = doc.querySelector("[data-usage-choice]");
    if (!slot || !slot.hidden) return;
    const label = doc.createElement("label");
    const input = doc.createElement("input");
    input.type = "checkbox";
    const info = doc.createElement("a");
    info.href = "https://yople.org/privacy";
    info.textContent = "Privacy";
    const status = doc.createElement("span");
    status.setAttribute("role","status");
    const sync = () => {
      input.checked = consented();
      input.disabled = unavailable || blocked();
      status.textContent = unavailable ? " Storage unavailable. Sharing is off in this tab." :
        input.disabled ? " Sharing is off by browser preference." : "";
    };
    input.addEventListener("change", e => {
      if (e.isTrusted) choose(input.checked);
      sync();
    });
    view.addEventListener("storage", e => {
      if (e.key === key || e.key === null) sync();
    });
    label.append(input," Share optional Yople usage counts on this site. ");
    slot.lang = "en";
    slot.append(label, info, status);
    sync();
    slot.hidden = false;
    if (slot.dataset.usageChoice === "docs") void report("yople-docs-open");
    if (slot.dataset.usageChoice === "record") void report("yople-record-open");
    if (allowed.has("yople-download-click")) doc.addEventListener("click", e => {
      if (e.isTrusted && !e.defaultPrevented &&
          e.target?.closest?.("a[href]")?.href === "https://yople.org/yople.zip")
        void report("yople-download-click");
    });
  }
  return {mount,report,choose};
}

export const usage = typeof window === "undefined" ? null : createUsage(window);
usage?.mount();
