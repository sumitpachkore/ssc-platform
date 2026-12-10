// ConceptLab service worker: makes the app installable, loads the shell fast, opens the app without a
// connection, plays lessons saved for offline (decrypting them only inside the app, see vault.js) and shows
// study reminders. API calls and online lesson media always go to the network.
const VERSION = "cl-v28";
const SHELL = ["/offline.html", "/manifest.json", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/favicon-32.png", "/vault.js?v=1", "/study.js?v=4", "/consent.js?v=1", "/account.js?v=2", "/drm.js?v=2"];
importScripts("/vault.js?v=1");

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET") return;

  // Saved lessons: decrypted piece by piece for the app's own player.
  if (url.origin === location.origin && url.pathname.startsWith("/vault/")) {
    e.respondWith(VAULT.serve(req).catch(() => new Response("Couldn't play the saved lesson", { status: 500 })));
    return;
  }

  // Never touch the API, online lesson media (video range requests) or the admin page.
  if (url.origin === location.origin &&
      (url.pathname.startsWith("/api/") || url.pathname.startsWith("/media/") || url.pathname.startsWith("/admin"))) return;

  // Page loads: always from the network so students get the latest app. A copy is kept so the app still opens
  // with no connection (to watch saved lessons); without one, show the offline page.
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then(res => {
      if (res.ok && url.pathname === "/") { const copy = res.clone(); caches.open(VERSION).then(c => c.put("/", copy)); }
      return res;
    }).catch(async () => (url.pathname === "/" && await caches.match("/", { ignoreSearch: true })) || caches.match("/offline.html")));
    return;
  }

  // Scripts, icons, manifest and Google Fonts: serve from cache, refresh in the background.
  const fonts = url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com";
  if (url.origin === location.origin || fonts) {
    e.respondWith(caches.open(VERSION).then(async c => {
      const hit = await c.match(req);
      const net = fetch(req).then(res => { if (res.ok || res.type === "opaque") c.put(req, res.clone()); return res; }).catch(() => hit);
      return hit || net;
    }));
  }
});

// Study reminders (web push): the server sends {title, body, url, tag}.
self.addEventListener("push", e => {
  let d = {}; try { d = e.data ? e.data.json() : {}; } catch { d = { body: e.data && e.data.text() }; }
  e.waitUntil(Promise.all([
    self.registration.showNotification(d.title || "ConceptLab", {
      body: d.body || "", tag: d.tag || "conceptlab", renotify: true, icon: "/icons/icon-192.png", badge: "/icons/favicon-32.png",
      data: { url: d.url || "/#/home" } }),
    // the number on the app icon, and a nudge to open pages to refresh their bell
    d.count != null && self.navigator.setAppBadge ? self.navigator.setAppBadge(d.count).catch(() => {}) : null,
    clients.matchAll({ type: "window" }).then(l => l.forEach(w => w.postMessage({ type: "note" })))]));
});

self.addEventListener("notificationclick", e => {
  e.notification.close();
  const target = new URL(e.notification.data?.url || "/#/home", location.origin).href;
  e.waitUntil(clients.matchAll({ type: "window", includeUncontrolled: true }).then(list => {
    for (const w of list) if (new URL(w.url).origin === location.origin) { w.navigate(target).catch(() => {}); return w.focus(); }
    return clients.openWindow(target);
  }));
});
