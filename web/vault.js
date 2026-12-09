// ConceptLab offline vault, shared by the app page and the service worker.
// Saved lessons live only inside the app's private browser storage (IndexedDB), never in the phone's
// Downloads or gallery. Every 1 MB piece is encrypted with AES-GCM using a key the browser creates and
// refuses to export, so the stored pieces can't be played by any other app or copied to another device.
// The service worker decrypts pieces only while the app plays them, only for the signed-in student and only
// until the licence date. Signing out deletes everything, the key included.
const VAULT = (() => {
  const NAME = "cl-vault", CHUNK = 1 << 20;
  let dbp = null;
  const open = () => dbp || (dbp = new Promise((res, rej) => {
    const r = indexedDB.open(NAME, 1);
    r.onupgradeneeded = () => { r.result.createObjectStore("meta"); r.result.createObjectStore("chunks"); };
    r.onsuccess = () => { const d = r.result; d.onversionchange = () => { d.close(); dbp = null; }; res(d); };
    r.onerror = () => { dbp = null; rej(r.error); };
  }));
  const req = r => new Promise((res, rej) => { r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
  const tx = async (store, mode, fn) => { const d = await open(); const t = d.transaction(store, mode); const out = fn(t.objectStore(store));
    await new Promise((res, rej) => { t.oncomplete = res; t.onerror = () => rej(t.error); t.onabort = () => rej(t.error || new Error("aborted")); });
    return out instanceof IDBRequest ? out.result : out; };
  const get = (store, k) => open().then(d => req(d.transaction(store).objectStore(store).get(k)));
  const put = (store, k, v) => tx(store, "readwrite", s => s.put(v, k));
  const del = (store, k) => tx(store, "readwrite", s => s.delete(k));
  const now = () => Date.now() / 1000;

  async function key() {
    let k = await get("meta", "key");
    if (!k) { k = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]); await put("meta", "key", k); }
    return k;
  }
  const aad = (id, f, i) => new TextEncoder().encode(`${id}/${f}/${i}`);
  const ck = (id, f, i) => `${id}/${f}/${i}`;

  // -------- used by the page --------
  async function list() {
    const d = await open(), all = await req(d.transaction("meta").objectStore("meta").getAll(IDBKeyRange.bound("t:", "t:\uffff")));
    return all.filter(m => m && m.done);
  }
  const info = id => get("meta", "t:" + id);
  async function remove(id) {
    await tx("chunks", "readwrite", s => s.delete(IDBKeyRange.bound(`${id}/`, `${id}/\uffff`)));
    await del("meta", "t:" + id);
  }
  async function wipe() {
    if (dbp) { (await dbp).close(); dbp = null; }
    await new Promise(res => { const r = indexedDB.deleteDatabase(NAME); r.onsuccess = r.onerror = r.onblocked = () => res(); });
  }
  async function setUser(uid) {
    const was = await get("meta", "uid");
    if (was != null && was !== uid) { await wipe(); }   // another student signed in on this phone: nothing of theirs stays
    await put("meta", "uid", uid);
  }
  // lic: {id, exp, uid, files:[{k,url}]}, topic: the lesson data shown on the page. onProgress(done, total)
  async function save(lic, topic, onProgress, signal) {
    const k = await key(), files = {}; let done = 0, total = 0;
    await remove(lic.id);
    await put("meta", "t:" + lic.id, { id: lic.id, done: false, saved: now() });
    try {
      const resps = [];
      for (const f of lic.files) {
        const r = await fetch(f.url, { cache: "no-store", signal });
        if (!r.ok) throw new Error("download " + r.status);
        const n = +r.headers.get("content-length") || 0; total += n; resps.push([f, r, n]);
      }
      for (const [f, r, n] of resps) {
        const rd = r.body.getReader(); let buf = new Uint8Array(CHUNK), fill = 0, i = 0, size = 0;
        const flush = async () => {
          if (!fill) return; const iv = crypto.getRandomValues(new Uint8Array(12));
          const enc = await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: aad(lic.id, f.k, i) }, k, buf.slice(0, fill));
          await put("chunks", ck(lic.id, f.k, i), { iv, d: enc }); i++; size += fill; fill = 0;
        };
        for (;;) {
          const { done: end, value } = await rd.read(); if (end) break;
          let o = 0;
          while (o < value.length) { const m = Math.min(CHUNK - fill, value.length - o); buf.set(value.subarray(o, o + m), fill); fill += m; o += m; if (fill === CHUNK) await flush(); }
          done += value.length; onProgress && onProgress(done, Math.max(total, done));
        }
        await flush();
        files[f.k] = { size, n: i, type: (r.headers.get("content-type") || "application/octet-stream").split(";")[0] };
      }
      const local = JSON.parse(JSON.stringify(topic));
      for (const l of local.lessons || []) {
        const s = l.lang === "all" ? "" : "_" + l.lang;
        for (const [u, p] of [["video_url", "v"], ["audio_url", "a"], ["subs_url", "s"]]) l[u] = files[p + s] ? `/vault/${lic.id}/${p + s}` : null;
        l.note_url = null;
      }
      await put("meta", "t:" + lic.id, { id: lic.id, done: true, saved: now(), exp: lic.exp, uid: lic.uid, files, topic: local,
                                          bytes: Object.values(files).reduce((a, f) => a + f.size, 0) });
    } catch (e) { await remove(lic.id).catch(() => {}); throw e; }
  }
  async function renew(map) {   // {id: exp} from the server
    for (const [id, exp] of Object.entries(map)) { const m = await info(id); if (m && m.done) { m.exp = exp; await put("meta", "t:" + id, m); } }
  }
  async function usable(id) {
    const m = await info(id), uid = await get("meta", "uid");
    return !!(m && m.done && m.uid === uid && m.exp > now());
  }

  // -------- used by the service worker: /vault/<id>/<file> --------
  async function serve(request) {
    // only the app's own player may read a saved lesson: not the address bar, a download or a script
    if (!["video", "audio", "track"].includes(request.destination)) return new Response("Saved lessons play only inside the ConceptLab app", { status: 403 });
    const u = new URL(request.url), [, , id, f] = u.pathname.split("/");
    const m = await info(id), uid = await get("meta", "uid"), seen = (await get("meta", "seen")) || 0, t = now();
    if (!m || !m.done || m.uid !== uid) return new Response("Not saved on this device", { status: 404 });
    if (t + 86400 < seen) return new Response("Check the date and time on your phone", { status: 403 });   // clock moved back
    if (m.exp < t) return new Response("Go online to keep watching this saved lesson", { status: 403 });
    if (t > seen) put("meta", "seen", t);
    const file = m.files[f]; if (!file) return new Response("Not saved", { status: 404 });
    const k = await key(), size = file.size, rg = /bytes=(\d*)-(\d*)/.exec(request.headers.get("range") || "");
    let start = 0, end = size - 1, partial = !!rg;
    if (rg) {
      if (rg[1] === "" && rg[2]) { start = Math.max(0, size - +rg[2]); }
      else { start = +rg[1] || 0; if (rg[2]) end = Math.min(+rg[2], size - 1); }
      if (start >= size) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
    }
    if (end - start + 1 > 3 * CHUNK) { end = start + 3 * CHUNK - 1; partial = true; }   // hand out a few MB at a time
    const first = Math.floor(start / CHUNK), last = Math.floor(end / CHUNK), out = new Uint8Array(end - start + 1);
    for (let i = first; i <= last; i++) {
      const c = await get("chunks", ck(id, f, i)); if (!c) return new Response("Damaged copy: delete and save again", { status: 500 });
      const plain = new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: c.iv, additionalData: aad(id, f, i) }, k, c.d));
      const s = Math.max(start, i * CHUNK) - i * CHUNK, e = Math.min(end, i * CHUNK + plain.length - 1) - i * CHUNK;
      out.set(plain.subarray(s, e + 1), i * CHUNK + s - start);
    }
    const h = { "Content-Type": file.type, "Content-Length": String(out.length), "Accept-Ranges": "bytes", "Cache-Control": "no-store" };
    if (partial) h["Content-Range"] = `bytes ${start}-${end}/${size}`;
    return new Response(out, { status: partial ? 206 : 200, headers: h });
  }

  return { list, info, save, remove, wipe, setUser, renew, usable, serve, CHUNK };
})();
