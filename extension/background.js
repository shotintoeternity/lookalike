// Copyright (c) 2026 the Lookalike authors. SPDX-License-Identifier: MIT OR Apache-2.0
// Adds up what each frame of a tab found and shows the number on the button. Holds the settings. No network.
const api = globalThis.browser || chrome;
let line = Promise.resolve();
const inTurn = work => (line = line.then(work, work).catch(() => {}));  // one at a time, so two frames cannot overwrite each other

async function badge(tabId, counts) {
  const n = Object.values(counts).reduce((a, b) => a + b, 0);
  await api.action.setBadgeText({ tabId, text: n ? (n > 99 ? "99+" : String(n)) : "" });
  await api.action.setBadgeBackgroundColor({ tabId, color: "#b00020" });
  if (api.action.setBadgeTextColor) await api.action.setBadgeTextColor({ tabId, color: "#ffffff" });
  await api.action.setTitle({ tabId, title: n ? `Lookalike check: ${n} to look at closely` : "Lookalike check" });
}

const siteOf = url => { try { const u = new URL(url); return u.hostname || u.protocol; } catch { return ""; } };
async function isOn(tab) {
  const { off = [], paused = false } = await api.storage.local.get(["off", "paused"]);
  return !paused && !off.includes(siteOf(tab && tab.url || ""));
}

api.runtime.onMessage.addListener((message, sender, reply) => {
  if (!sender.tab || sender.id !== api.runtime.id) return;
  if (message.ask === "on") { isOn(sender.tab).then(reply, () => reply(true)); return true; }
  if (typeof message.count === "number") inTurn(async () => {
    const id = sender.tab.id, key = `tab${id}`, frame = sender.documentId || String(sender.frameId);
    const old = (await api.storage.session.get(key))[key] || {};
    // A new main page starts the count again. Its frames may have reported before it, so they are asked once more.
    const fresh = message.start && sender.frameId === 0, counts = fresh ? {} : old;
    if (message.count) counts[frame] = message.count; else delete counts[frame];
    await api.storage.session.set({ [key]: counts });
    await badge(id, counts);
    if (fresh) api.tabs.sendMessage(id, { again: true }).catch(() => {});
  });
});
api.tabs.onRemoved.addListener(id => inTurn(() => api.storage.session.remove(`tab${id}`)));
