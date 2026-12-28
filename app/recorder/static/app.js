/* Tanglish Recorder: single-page app (no framework).
   Routes: #/  dashboard · #/slot/SPK_001  details · #/rec/SPK_001/3  record clip 3 · #/mic[/SPK_001]  mic check */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const app = $("#app");
const S = { me: null, slots: [], filter: { split: "all", gender: "all", status: "all" } };
const MAX_SEC = 30;

const CONSENT_VERSION = 2;   // bump with any change to CONSENT_TA / CONSENT_EN (D-063)
const CONSENT_TA = "இது ஒரு college project. Tamil உம் English உம் கலந்து பேசுறத (Tanglish) புரிஞ்சுக்குற speech recognition system உருவாக்குறோம். நீங்க 20 சின்ன situation களுக்கு உங்க சொந்த வார்த்தைகள்ல பேசுவீங்க, அது record ஆகும். உங்க பேரு, phone number தனியா ஒரு private file ல மட்டும் இருக்கும் (project team மட்டும் பார்க்க முடியும், யாருக்கும் share பண்ண மாட்டோம்); recording கூட ஒரு number (SPK_xxx) மட்டும் தான் இருக்கும். உங்க real Aadhaar, phone number, பேரு எதுவும் சொல்லாதீங்க; card ல இருக்குற dummy number மட்டும் சொல்லுங்க. எப்போ வேணாலும் நிறுத்தலாம், உங்க recording ஐ delete பண்ண சொல்லலாம்.";
const CONSENT_EN = "This is a college research project on recognising Tamil-English (Tanglish) speech. You will answer 20 short situations in your own words, and your voice will be recorded. Your name and phone number are kept in a separate private file that only the project team can open and that is never published or shared; the recordings carry only an ID (SPK_xxx). Do not say any real Aadhaar, phone number or name; use only the dummy numbers on the cards. You can stop at any time and ask us to delete your recordings.";

/* ------------------------------------------------------------ helpers */
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
const cap = s => (s ? s[0].toUpperCase() + s.slice(1) : "");
const splitName = s => ({ test: "Test", dev: "Dev", train: "Train" }[s] || s);

let toastTimer;
function toast(msg, kind = "") {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show " + kind;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = "toast"), 2600);
}

async function api(path, opts = {}) {
  const r = await fetch(path, { credentials: "same-origin", ...opts });
  if (r.status === 401 && !path.endsWith("/login")) {
    S.me = null;
    location.hash = "#/";
    render();
    throw new Error("Please log in again.");
  }
  let data = null;
  try { data = await r.json(); } catch (_) { /* empty */ }
  if (!r.ok) throw new Error((data && data.detail) || `Error ${r.status}`);
  return data;
}

function genderDot(g, cls = "") {
  return `<span class="gender ${g} ${cls}" title="${g === "M" ? "Male" : "Female"}">${g === "M" ? "M" : "F"}</span>`;
}
function badges(s) {
  return `<span class="badge ${s.split}">${splitName(s.split)}</span><span class="badge ${s.tier}">${s.tier}</span>` +
    (s.pilot === "yes" ? `<span class="badge pilot">pilot</span>` : "");
}
const STATUS_TEXT = { open: "Open", details: "Details saved", recording: "Recording", done: "Done" };

function guessDevice() {
  const ua = navigator.userAgent;
  if (/iPhone/.test(ua)) return "iPhone";
  if (/iPad/.test(ua)) return "iPad";
  if (/Android/.test(ua)) return "Android phone";
  if (/Macintosh/.test(ua)) return "MacBook (built-in mic)";
  if (/Windows/.test(ua)) return "Windows laptop (built-in mic)";
  return "";
}

/* ------------------------------------------------------------ recorder (Web Audio -> WAV) */
const Rec = {
  stream: null, ctx: null, src: null, proc: null, chunks: [], on: false, t0: 0, tick: null, onLevel: null, onTick: null,
  async ensure() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error("This browser cannot record. Open the link in Chrome or Safari (https).");
    }
    if (!this.stream || !this.stream.active) {
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 },
      });
    }
    if (!this.ctx || this.ctx.state === "closed") this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (this.ctx.state === "suspended") await this.ctx.resume();
  },
  async start() {
    await this.ensure();
    this.chunks = [];
    this.src = this.ctx.createMediaStreamSource(this.stream);
    this.proc = this.ctx.createScriptProcessor(4096, 1, 1);
    this.proc.onaudioprocess = e => {
      if (!this.on) return;
      const d = e.inputBuffer.getChannelData(0);
      this.chunks.push(new Float32Array(d));
      let sum = 0;
      for (let i = 0; i < d.length; i += 4) sum += d[i] * d[i];
      if (this.onLevel) this.onLevel(Math.sqrt(sum / (d.length / 4)));
    };
    this.src.connect(this.proc);
    this.proc.connect(this.ctx.destination);
    this.on = true;
    this.t0 = performance.now();
    this.tick = setInterval(() => this.onTick && this.onTick((performance.now() - this.t0) / 1000), 100);
  },
  stop() {
    this.on = false;
    clearInterval(this.tick);
    try { this.src.disconnect(); this.proc.disconnect(); } catch (_) { /* already */ }
    const n = this.chunks.reduce((a, c) => a + c.length, 0);
    const pcm = new Float32Array(n);
    let o = 0;
    for (const c of this.chunks) { pcm.set(c, o); o += c.length; }
    this.chunks = [];
    return { blob: encodeWav(pcm, this.ctx.sampleRate), sec: n / this.ctx.sampleRate };
  },
  release() {
    if (this.on) this.stop();
    if (this.stream) this.stream.getTracks().forEach(t => t.stop());
    this.stream = null;
    if (this.ctx) this.ctx.close().catch(() => {});
    this.ctx = null;
  },
};

function encodeWav(pcm, rate) {
  const buf = new ArrayBuffer(44 + pcm.length * 2);
  const v = new DataView(buf);
  const w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  w(0, "RIFF"); v.setUint32(4, 36 + pcm.length * 2, true); w(8, "WAVE"); w(12, "fmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, rate, true);
  v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, "data");
  v.setUint32(40, pcm.length * 2, true);
  for (let i = 0, o = 44; i < pcm.length; i++, o += 2) {
    const s = Math.max(-1, Math.min(1, pcm[i]));
    v.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}

/* keep the mic open while moving between clips (no repeated permission prompts); release it elsewhere */
function releaseUnlessRecording() {
  if (!/^#\/(rec|mic)\//.test(location.hash)) Rec.release();
  else if (Rec.on) Rec.stop();
}

/* ------------------------------------------------------------ router */
let cleanup = null;
window.addEventListener("hashchange", () => {
  if (S.dirty && !confirm("This recording is not saved yet. Leave anyway?")) {
    history.replaceState(null, "", S.dirtyHash);
    return;
  }
  render();
});

async function render() {
  if (cleanup) { cleanup(); cleanup = null; }
  S.dirty = false;
  if (!S.me) {
    try { const m = await api("/api/me"); S.meta = m; S.me = m.user ? m : null; } catch (_) { S.me = null; }
  }
  if (!S.me) return viewLogin();
  $("#topbar").hidden = false;
  document.body.classList.remove("login");
  $("#avatar").textContent = S.me.user[0];
  $("#whoName").textContent = S.me.user + (S.me.admin ? " · owner" : "");
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  window.scrollTo(0, 0);
  try {
    if (parts[0] === "slot" && parts[1]) return await viewSlot(parts[1], parts[2] === "edit");
    if (parts[0] === "rec" && parts[1]) return await viewRec(parts[1], +parts[2] || 0);
    if (parts[0] === "mic") return await viewMic(parts[1]);
    if (parts[0] === "recordings") return await viewLibrary(parts[1]);
    return await viewDashboard();
  } catch (e) {
    app.innerHTML = `<div class="panel"><h2>Something went wrong</h2><p class="sub">${esc(e.message)}</p>
      <a class="btn light" href="#/">Back to dashboard</a></div>`;
  }
}

$("#logoutBtn").onclick = async () => {
  await api("/api/logout", { method: "POST" }).catch(() => {});
  Rec.release();
  S.me = null;
  location.hash = "#/";
  render();
};

/* ------------------------------------------------------------ login */
function viewLogin() {
  $("#topbar").hidden = true;
  document.body.classList.add("login");
  const users = (S.meta && S.meta.users) || [];
  let sel = localStorage.getItem("rec_last_user") || "";
  app.innerHTML = `
  <div class="login-wrap">
    <form class="login-card" id="loginForm" autocomplete="on">
      <div class="logo">🎙️</div>
      <h1>Tanglish Recorder</h1>
      <p class="sub">Tamil Nadu e-Sevai speech collection. Who is recording today?</p>
      <div class="people">${users.map(u => `
        <button type="button" class="person ${u === sel ? "sel" : ""}" data-u="${esc(u)}">
          <span class="avatar">${esc(u[0])}</span>
          <span><span class="n">${esc(u)}</span><small>${u === "aditya" ? "Owner" : "Collector"}</small></span>
        </button>`).join("")}</div>
      <input type="text" name="username" id="lu" value="${esc(sel)}" autocomplete="username" hidden>
      <div class="field"><label for="lp">Password</label>
        <input type="password" id="lp" autocomplete="current-password" placeholder="Your password" required></div>
      <div class="err" id="lerr"></div>
      <button class="btn primary block" type="submit">Log in</button>
      <div class="login-foot">Recordings go only to the project's private storage.</div>
    </form>
  </div>`;
  app.querySelectorAll(".person").forEach(b => (b.onclick = () => {
    sel = b.dataset.u;
    $("#lu").value = sel;
    app.querySelectorAll(".person").forEach(x => x.classList.toggle("sel", x === b));
    $("#lp").focus();
  }));
  $("#loginForm").onsubmit = async e => {
    e.preventDefault();
    if (!sel) { $("#lerr").textContent = "Tap your name first."; return; }
    try {
      await api("/api/login", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user: sel, password: $("#lp").value }) });
      localStorage.setItem("rec_last_user", sel);
      S.me = null;
      location.hash = "#/";
      render();
    } catch (err) { $("#lerr").textContent = err.message; }
  };
}

/* ------------------------------------------------------------ dashboard */
function sectionOf(s) {
  if (s.pilot === "yes") return "1 · Pilot (record first)";
  if (s.tier === "stretch") return "5 · Stretch (extra, if time allows)";
  return { test: "2 · Test speakers", dev: "3 · Dev speakers", train: "4 · Train speakers" }[s.split];
}

async function viewDashboard() {
  app.innerHTML = `<div class="spinner"></div>`;
  S.slots = await api("/api/slots");
  const sl = S.slots;
  const done = sl.filter(s => s.status === "done").length;
  const coreDone = sl.filter(s => s.status === "done" && s.tier === "core").length;
  const clips = sl.reduce((a, s) => a + s.clips_done, 0);
  const mine = sl.filter(s => s.collector_user === S.me.user);
  const pct = (a, b) => Math.round((100 * a) / b);
  const next = sl.find(s => s.status === "open");

  app.innerHTML = `
  <div class="page-head">
    <div><h1>Hi ${esc(cap(S.me.user))} 👋</h1><p>Pick a speaker slot. Slots are in recording order: pilot → test → dev → train → stretch.</p></div>
    <div class="actions" style="flex:none"><a class="btn light" href="#/mic">🎧 Mic check</a><a class="btn light" href="#/recordings">🎵 Recordings</a>
      ${next ? `<a class="btn primary" href="#/slot/${next.speaker_id}">Next open: ${next.speaker_id}</a>` : ""}</div>
  </div>
  <div class="stats">
    <div class="stat"><div class="k">Speakers done</div><div class="v">${done}<small> / 60</small></div><div class="bar ok"><i style="width:${pct(done, 60)}%"></i></div></div>
    <div class="stat"><div class="k">Core (minimum 48)</div><div class="v">${coreDone}<small> / 48</small></div><div class="bar"><i style="width:${pct(coreDone, 48)}%"></i></div></div>
    <div class="stat"><div class="k">Clips saved</div><div class="v">${clips}<small> / 1200</small></div><div class="bar"><i style="width:${pct(clips, 1200)}%"></i></div></div>
    <div class="stat"><div class="k">Your speakers</div><div class="v">${mine.length}<small> · ${mine.reduce((a, s) => a + s.clips_done, 0)} clips</small></div><div class="bar"><i style="width:${pct(mine.filter(s => s.status === "done").length, Math.max(1, mine.length))}%"></i></div></div>
  </div>
  ${S.me.admin ? `
  <div class="panel admin">
    <h2>Owner downloads</h2><p class="sub">Everything saved so far. Keep these files out of git (save them under data/private/).</p>
    <div class="row">
      <a class="dl" href="/api/export/speakers.csv"><span class="ic">👥</span><span><b>Speakers CSV</b><small>details + personal info + progress</small></span></a>
      <a class="dl" href="/api/export/clips.csv"><span class="ic">📄</span><span><b>Clips CSV</b><small>one row per clip with its card</small></span></a>
      <a class="dl" href="/api/export/audio.zip" id="zipBtn"><span class="ic">🗂️</span><span><b>All audio (.zip)</b><small>16 kHz WAV, folder per speaker</small></span></a>
    </div>
  </div>` : ""}
  <div class="filters" id="filters"></div>
  <div id="tiles"></div>`;
  if ($("#zipBtn")) $("#zipBtn").onclick = () => toast("Preparing the zip… the download starts in a moment.");
  drawFilters();
  drawTiles();
}

function drawFilters() {
  const f = S.filter, sl = S.slots;
  const cnt = fn => sl.filter(fn).length;
  const chips = [
    ["split", "all", "All", sl.length], ["split", "test", "Test", cnt(s => s.split === "test")],
    ["split", "dev", "Dev", cnt(s => s.split === "dev")], ["split", "train", "Train", cnt(s => s.split === "train")],
    ["gender", "M", "Male", cnt(s => s.gender === "M")], ["gender", "F", "Female", cnt(s => s.gender === "F")],
    ["status", "open", "Open", cnt(s => s.status === "open")],
    ["status", "progress", "In progress", cnt(s => s.status === "details" || s.status === "recording")],
    ["status", "done", "Done", cnt(s => s.status === "done")],
    ["status", "mine", "Mine", cnt(s => s.collector_user === S.me.user)],
  ];
  $("#filters").innerHTML = chips.map(([k, v, label, c]) =>
    `<button class="chip ${f[k] === v ? "on" : ""}" data-k="${k}" data-v="${v}">${label}<span class="c">${c}</span></button>`).join("");
  $("#filters").querySelectorAll(".chip").forEach(b => (b.onclick = () => {
    const { k, v } = b.dataset;
    if (k === "split") f.split = v;
    else f[k] = f[k] === v ? "all" : v;
    drawFilters();
    drawTiles();
  }));
}

function drawTiles() {
  const f = S.filter;
  const rows = S.slots.filter(s =>
    (f.split === "all" || s.split === f.split) && (f.gender === "all" || s.gender === f.gender) &&
    (f.status === "all" || (f.status === "progress" ? ["details", "recording"].includes(s.status) :
      f.status === "mine" ? s.collector_user === S.me.user : s.status === f.status)));
  if (!rows.length) { $("#tiles").innerHTML = `<div class="empty-state">No slots match these filters.</div>`; return; }
  let html = "", cur = "";
  for (const s of rows) {
    const sec = sectionOf(s);
    if (sec !== cur) { if (cur) html += "</div>"; html += `<div class="section-title">${sec}</div><div class="tiles">`; cur = sec; }
    const locked = s.collector_user && s.collector_user !== S.me.user && !S.me.admin;
    const by = s.collector_user ? `by ${cap(s.collector_user)}` : "";
    html += `
      <a class="tile ${s.split} ${s.status === "done" ? "done" : ""} ${locked ? "locked" : ""}" href="#/slot/${s.speaker_id}">
        <div class="top"><span class="ord">#${s.record_order}</span>${genderDot(s.gender)}</div>
        <div class="id">${s.speaker_id}</div>
        <div class="badges">${badges(s)}</div>
        <div class="nm ${s.name ? "" : "empty"}">${s.name ? esc(s.name) : "No speaker yet"}${by ? `<small>${esc(by)}</small>` : ""}</div>
        <div class="bar ${s.status === "done" ? "ok" : ""}"><i style="width:${(100 * s.clips_done) / 20}%"></i></div>
        <div class="foot"><span class="status-pill ${s.status}">${STATUS_TEXT[s.status]}</span><span>${s.clips_done}/20</span></div>
      </a>`;
  }
  $("#tiles").innerHTML = html + "</div>";
}

/* ------------------------------------------------------------ slot: details form / summary */
async function viewSlot(spk, edit) {
  app.innerHTML = `<div class="spinner"></div>`;
  const d = await api(`/api/slot/${spk}`);
  S.cur = d;
  const s = d.slot, det = d.details, per = d.personal || {};
  const gWord = s.gender === "M" ? "male" : "female";
  const head = `
    <button class="back" onclick="location.hash='#/'">← All speakers</button>
    <div class="panel"><div class="slot-hero">${genderDot(s.gender)}
      <div><h1>${s.speaker_id}</h1><div class="badges">${badges(s)}<span class="badge core">#${s.record_order} in order</span></div></div></div></div>`;

  if (!d.can_edit) {
    app.innerHTML = head + `<div class="panel"><h2>🔒 Being recorded by ${esc(cap(det.collector))}</h2>
      <p class="sub">${esc(per.name || "")} · ${s.clips_done}/20 clips. Only ${esc(cap(det.collector))} or the owner can change this slot.</p>
      <a class="btn light" href="#/">Back</a></div>`;
    return;
  }

  if (det && !edit) {
    const firstOpen = (d.cards.find(c => !c.saved) || d.cards[d.cards.length - 1]).clip_no;
    const started = d.cards.some(c => c.saved);
    app.innerHTML = head + `
    <div class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px">
        <h2>${esc(per.name)}</h2><span class="actions" style="flex:none"><a class="btn light sm" href="#/recordings/${spk}">🎵 Listen</a><a class="btn light sm" href="#/slot/${spk}/edit">Edit details</a></span></div>
      <dl class="kv">
        <div><dt>Phone</dt><dd>${esc(per.phone || "—")}</dd></div>
        <div><dt>College / work</dt><dd>${esc(per.college || "—")}</dd></div>
        <div><dt>Age</dt><dd>${esc(det.age_band)}</dd></div>
        <div><dt>Home district</dt><dd>${esc(det.home_district)}</dd></div>
        <div><dt>Device</dt><dd>${esc(det.phone_model)}</dd></div>
        <div><dt>Quiet / noisy place</dt><dd>${esc(det.quiet_room || "—")} / ${esc(det.noisy_place || "—")}</dd></div>
        <div><dt>Consent</dt><dd>Research ✔ · Public release ${det.consent_release ? "✔" : "✘"}</dd></div>
        <div><dt>Collector</dt><dd>${esc(cap(det.collector))} · ${esc(det.session_date)}</dd></div>
      </dl>
    </div>
    <div class="panel">
      <h3>Clips · ${s.clips_done}/20 saved</h3>
      <div class="dots">${d.cards.map(c => `<a class="dot ${c.saved ? (c.warnings.length ? "warned" : "saved") : ""}" href="#/rec/${spk}/${c.clip_no}" title="Clip ${c.clip_no}">${c.clip_no}</a>`).join("")}</div>
      <div class="actions" style="margin-top:16px">
        ${s.clips_done >= 20 ? `<a class="btn ok" href="#/rec/${spk}/1">✔ All 20 done · review clips</a>` :
          started ? `<a class="btn primary" href="#/rec/${spk}/${firstOpen}">Continue · clip ${firstOpen} →</a>` :
          `<a class="btn primary" href="#/mic/${spk}">Start: mic check + practice →</a><a class="btn light" href="#/rec/${spk}/1">Skip practice</a>`}
      </div>
    </div>`;
    return;
  }

  const dv = det || {};
  const noisySlot = d.cards.some(c => c.room === "noisy");   // test speakers only (D-050)
  app.innerHTML = head + `
  <form id="detForm" autocomplete="off">
    <div class="panel">
      <h2>Speaker details</h2><p class="sub">Personal info stays private (owner's export only). The dataset keeps only ${spk}.</p>
      <div class="grid2">
        <div class="field"><label>Speaker name <span class="req">*</span></label><input type="text" name="name" value="${esc(per.name)}" placeholder="Full name" required></div>
        <div class="field"><label>Phone number</label><input type="tel" name="phone" value="${esc(per.phone)}" placeholder="10-digit mobile (optional)" inputmode="tel"></div>
        <div class="field"><label>College / work</label><input type="text" name="college" value="${esc(per.college)}" placeholder="e.g. PSG Tech, 3rd yr ECE"></div>
        <div class="field"><label>Home district <span class="req">*</span></label>
          <select name="home_district" required><option value="">Choose district…</option>
          ${S.meta.districts.map(x => `<option ${x === dv.home_district ? "selected" : ""}>${esc(x)}</option>`).join("")}</select>
          <span class="hint">Where they grew up (affects accent).</span></div>
      </div>
      <div class="field"><label>Age <span class="req">*</span></label>
        <div class="seg" id="ageSeg">${S.meta.age_bands.map(a => `<button type="button" data-v="${a}" class="${a === dv.age_band ? "on" : ""}">${a}</button>`).join("")}</div></div>
    </div>
    <div class="panel">
      <h2>Session</h2><p class="sub">${noisySlot ? "Test speaker: clips 1–13 in a quiet room, clips 14–20 with real noise in the same building." : "All 20 clips are recorded in a quiet room."}</p>
      <div class="grid2">
        <div class="field"><label>Recording device <span class="req">*</span></label><input type="text" name="phone_model" value="${esc(dv.phone_model || guessDevice())}" placeholder="e.g. Redmi Note 12, iPhone 13, laptop mic"></div>
        <div class="field"><label>Quiet room</label><input type="text" name="quiet_room" value="${esc(dv.quiet_room)}" placeholder="e.g. hostel room"></div>
        ${noisySlot || dv.noisy_place ? `<div class="field"><label>Noise used</label><input type="text" name="noisy_place" value="${esc(dv.noisy_place)}" placeholder="e.g. fan on full, corridor"></div>` : ""}
        <div class="field"><label>Notes</label><input type="text" name="notes" value="${esc(dv.notes)}" placeholder="anything unusual (cold, fast speaker…)"></div>
      </div>
    </div>
    <div class="panel">
      <h2>Consent</h2><p class="sub">Read this to the speaker (or let them read it), then tick.</p>
      <div class="consent-text"><p class="tamil">${CONSENT_TA}</p><p>${CONSENT_EN}</p></div>
      <label class="check ${det ? "on" : ""}"><input type="checkbox" name="gender_ok" ${det ? "checked" : ""}>
        <span><b>The speaker is ${gWord}</b><small>This slot is for a ${gWord} speaker. If not, go back and choose a ${gWord === "male" ? "female" : "male"} slot.</small></span></label>
      <label class="check ${det ? "on" : ""}"><input type="checkbox" name="consent_research" ${det ? "checked" : ""}>
        <span><b>Research use (required)</b><small>I agree that my recordings are used for this research project and its paper.</small></span></label>
      <label class="check ${dv.consent_release ? "on" : ""}"><input type="checkbox" name="consent_release" ${dv.consent_release ? "checked" : ""}>
        <span><b>Public dataset (optional)</b><small>My recordings may be shared publicly as part of an anonymous research dataset.</small></span></label>
      <div class="err" id="derr"></div>
      <div class="actions"><button class="btn primary" type="submit">${det ? "Save changes" : "Save & continue →"}</button>
        ${det ? `<a class="btn light" href="#/slot/${spk}">Cancel</a>` : ""}</div>
    </div>
  </form>`;
  let age = dv.age_band || "";
  $("#ageSeg").querySelectorAll("button").forEach(b => (b.onclick = () => {
    age = b.dataset.v;
    $("#ageSeg").querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
  }));
  app.querySelectorAll(".check input").forEach(i => (i.onchange = () => i.closest(".check").classList.toggle("on", i.checked)));
  $("#detForm").onsubmit = async e => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = Object.fromEntries(fd.entries());
    body.age_band = age;
    ["gender_ok", "consent_research", "consent_release"].forEach(k => (body[k] = fd.has(k)));
    body.consent_version = CONSENT_VERSION;   // the wording this page showed (an old cached page sends nothing = v1)
    try {
      await api(`/api/slot/${spk}/details`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      toast("Details saved", "ok");
      location.hash = det ? `#/slot/${spk}` : `#/mic/${spk}`;
    } catch (err) { $("#derr").textContent = err.message; }
  };
}

/* ------------------------------------------------------------ recorder widget (shared by mic check and clips) */
function recWidget(el, { onDone }) {
  el.innerHTML = `
    <div class="recbox">
      <div class="timer" id="timer">0:00</div>
      <div class="meter" id="meter">${"<i></i>".repeat(24)}</div>
      <button class="recbtn" id="recBtn" type="button" aria-label="Record">${ICON_MIC}</button>
      <div class="rec-hint" id="recHint">Tap to start recording</div>
      <div id="after"></div>
    </div>`;
  const bars = [...el.querySelectorAll(".meter i")];
  const levels = new Array(bars.length).fill(0);
  const btn = $("#recBtn", el), timer = $("#timer", el), hint = $("#recHint", el), meter = $("#meter", el);
  let take = null;
  Rec.onLevel = lv => {
    levels.shift();
    levels.push(Math.min(1, lv * 6));
    bars.forEach((b, i) => (b.style.height = `${4 + levels[i] * 30}px`));
  };
  Rec.onTick = t => {
    timer.textContent = `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
    timer.classList.toggle("warnt", t > MAX_SEC - 5);
    if (t >= MAX_SEC) stop();
  };
  function stop() {
    if (!Rec.on) return;
    take = Rec.stop();
    btn.classList.remove("on");
    document.body.classList.remove("recording");
    btn.innerHTML = ICON_MIC;
    meter.classList.remove("live");
    hint.textContent = take.sec >= MAX_SEC ? "Stopped at 30 s (maximum)." : "Listen back, then check & save.";
    onDone(take);
  }
  btn.onclick = async () => {
    if (Rec.on) return stop();
    try {
      $("#after", el).innerHTML = "";
      await Rec.start();
      S.dirty = true; S.dirtyHash = location.hash;
      btn.classList.add("on");
      document.body.classList.add("recording");
      btn.innerHTML = ICON_STOP;
      meter.classList.add("live");
      hint.textContent = "Recording… tap to stop";
    } catch (e) {
      const msg = e.name === "NotAllowedError" ? "Microphone blocked. Allow the mic in the browser's site settings, then reload." : e.message;
      hint.innerHTML = `<span style="color:var(--bad)">${esc(msg)}</span>`;
    }
  };
  return { after: $("#after", el), hint, reset() { take = null; timer.textContent = "0:00"; $("#after", el).innerHTML = ""; hint.textContent = "Tap to start recording"; bars.forEach(b => (b.style.height = "4px")); } };
}
const ICON_MIC = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="2" width="6" height="12" rx="3" fill="currentColor"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4"/></svg>`;
const ICON_STOP = `<svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2.5" fill="currentColor"/></svg>`;

function resultHtml(r, saved) {
  const st = r.stats ? `<div class="meta">${r.stats.dur} s · loudness ${r.stats.loud_db} dB · speech ${r.stats.speech_pct}%</div>` : "";
  if (r.hard && r.hard.length) return `<div class="result bad"><b>Please record again</b><ul>${r.hard.map(x => `<li>${esc(x)}</li>`).join("")}</ul>${st}</div>`;
  if (r.warn && r.warn.length) return `<div class="result warn"><b>${saved ? "Saved, with a warning" : "Check this"}</b><ul>${r.warn.map(x => `<li>${esc(x)}</li>`).join("")}</ul>${st}</div>`;
  return `<div class="result ok"><b>${saved ? "Saved ✔" : "Sounds good ✔"}</b>${st}</div>`;
}

function playerHtml(blob) {
  return `<audio controls src="${URL.createObjectURL(blob)}"></audio>`;
}

/* ------------------------------------------------------------ recordings: every speaker, play + delete */
async function viewLibrary(openSpk) {
  app.innerHTML = `<div class="spinner"></div>`;
  const rows = await api("/api/library");
  const f = { q: "", mine: false };
  const open = new Set(openSpk ? [openSpk] : []);
  app.innerHTML = `
    <button class="back" onclick="location.hash='#/'">← Dashboard</button>
    <div class="page-head"><div><h1>🎵 Recordings</h1>
      <p>Every speaker with saved details. Tap a speaker to play their clips; delete a bad clip and record it again.</p></div></div>
    <div class="lib-tools">
      <input type="text" id="libQ" placeholder="Search name or SPK id…" autocomplete="off">
      <button class="chip" id="libMine" type="button">Mine only</button>
    </div>
    <div id="libList"></div>`;
  const draw = () => {
    const q = f.q.toLowerCase();
    const list = rows.filter(r => (!f.mine || r.collector_user === S.me.user) &&
      (!q || r.speaker_id.toLowerCase().includes(q) || (r.name || "").toLowerCase().includes(q)));
    const total = list.reduce((a, r) => a + r.clips.length, 0);
    if (!list.length) {
      $("#libList").innerHTML = `<div class="empty-state">${rows.length ? "No speaker matches." : "No speakers yet. Open a slot on the dashboard to start."}</div>`;
      return;
    }
    $("#libList").innerHTML = `<p class="lib-count">${list.length} speaker${list.length > 1 ? "s" : ""} · ${total} clips</p>` + list.map(r => `
      <div class="spk ${open.has(r.speaker_id) ? "open" : ""}" data-spk="${r.speaker_id}">
        <button class="spk-head" type="button">
          ${genderDot(r.gender)}
          <span class="spk-main"><b>${r.speaker_id}</b> <span class="spk-name">${esc(r.name || "")}</span>
            <span class="spk-sub"><span class="badges">${badges(r)}</span><span>by ${esc(cap(r.collector_user || ""))}</span></span></span>
          <span class="spk-count ${r.clips.length >= 20 ? "full" : ""}">${r.clips.length}/20</span>
          <span class="chev">›</span>
        </button>
        <div class="spk-body">${open.has(r.speaker_id) ? clipList(r) : ""}</div>
      </div>`).join("");
    $("#libList").querySelectorAll(".spk-head").forEach(h => (h.onclick = () => {
      const box = h.parentElement, spk = box.dataset.spk;
      if (open.has(spk)) { open.delete(spk); box.classList.remove("open"); box.querySelector(".spk-body").innerHTML = ""; }
      else { open.add(spk); box.classList.add("open"); box.querySelector(".spk-body").innerHTML = clipList(rows.find(x => x.speaker_id === spk)); wire(box); }
    }));
    $("#libList").querySelectorAll(".spk.open").forEach(wire);
  };
  const clipList = r => {
    const clips = r.clips.length ? r.clips.map(c => `
      <div class="cliprow">
        <span class="num ${c.warnings.length ? "warned" : ""}">${c.clip_no}</span>
        <div class="ci"><b>${esc(c.topic)}</b>
          <small>${c.card_id} · ${c.dur} s · ${c.room}${c.take > 1 ? ` · take ${c.take}` : ""}${c.warnings.length ? ` · ⚠ ${esc(c.warnings[0].split(":")[0])}` : ""}</small></div>
        <audio controls preload="none" src="/api/audio/${r.speaker_id}/${c.clip_no}?t=${encodeURIComponent(c.time)}"></audio>
        ${r.can_edit ? `<button class="icon-btn" type="button" data-del="${c.clip_no}" title="Delete clip ${c.clip_no}">🗑</button>` : ""}
      </div>`).join("") : `<div class="empty-state" style="padding:16px 0">No clips saved yet.</div>`;
    return clips + `<div class="spk-actions">
      ${r.can_edit ? `<a class="btn light sm" href="#/rec/${r.speaker_id}">🎙️ Record / re-record</a>` : ""}
      <a class="btn light sm" href="#/slot/${r.speaker_id}">Details</a>
      ${r.can_delete_speaker ? `<button class="btn sm danger" type="button" data-delspk="1">Delete speaker</button>` : ""}</div>`;
  };
  const wire = box => {
    const spk = box.dataset.spk, r = rows.find(x => x.speaker_id === spk);
    box.querySelectorAll("[data-del]").forEach(b => (b.onclick = async () => {
      const n = +b.dataset.del;
      if (!confirm(`Delete clip ${n} of ${spk}?\nThe audio is removed for good; the speaker has to record this card again.`)) return;
      try {
        await api(`/api/slot/${spk}/clip/${n}`, { method: "DELETE" });
        r.clips = r.clips.filter(c => c.clip_no !== n);
        toast(`Clip ${n} deleted`, "ok");
        draw();
      } catch (e) { toast(e.message, "bad"); }
    }));
    const ds = box.querySelector("[data-delspk]");
    if (ds) ds.onclick = async () => {
      const typed = prompt(`This deletes ALL clips, details, name and phone of ${spk}, and makes the slot open again.\nIt cannot be undone. Type ${spk} to confirm:`);
      if (typed === null) return;
      if (typed.trim().toUpperCase() !== spk) { toast("Not deleted: the ID did not match.", "bad"); return; }
      try {
        await api(`/api/slot/${spk}`, { method: "DELETE" });
        rows.splice(rows.indexOf(r), 1);
        open.delete(spk);
        toast(`${spk} deleted`, "ok");
        draw();
      } catch (e) { toast(e.message, "bad"); }
    };
  };
  $("#libQ").oninput = e => { f.q = e.target.value.trim(); draw(); };
  $("#libMine").onclick = e => { f.mine = !f.mine; e.target.classList.toggle("on", f.mine); draw(); };
  draw();
  if (openSpk) { const el = document.querySelector(`.spk[data-spk="${openSpk}"]`); if (el) el.scrollIntoView({ block: "start" }); }
}

/* ------------------------------------------------------------ mic check + practice (nothing saved) */
async function viewMic(spk) {
  const meta = S.cur && S.cur.practice ? S.cur : spk ? await api(`/api/slot/${spk}`) : await api(`/api/slot/SPK_001`);
  const cards = meta.practice;
  let i = 0;
  cleanup = releaseUnlessRecording;
  app.innerHTML = `
    <button class="back" onclick="location.hash='${spk ? "#/slot/" + spk : "#/"}'">← ${spk ? spk : "Dashboard"}</button>
    <div class="page-head"><div><h1>🎧 Mic check & practice</h1><p>Nothing here is saved. Use it to test the microphone and to let the speaker warm up.</p></div></div>
    <div class="rec-layout">
      <div class="prompt"><div class="ph"><b id="pnum"></b><span class="cid">practice</span></div>
        <div class="pb"><p class="situation" id="ptext"></p>
          <div class="howto">உங்க சொந்த வார்த்தைகள்ல, friend கிட்ட பேசுற மாதிரி சொல்லுங்க.</div></div></div>
      <div class="rec-side"><div id="rw"></div>
        <div class="navrow"><button class="btn light" id="pnext" type="button">Next practice card</button>
        ${spk ? `<a class="btn primary" href="#/rec/${spk}/1" id="goRec">Start clip 1 →</a>` : ""}</div></div>
    </div>`;
  const show = () => {
    $("#pnum").textContent = `Practice ${i + 1} of ${cards.length}`;
    const [sit, words] = cards[i].split("Words to use:");
    $("#ptext").innerHTML = esc(sit.trim()) + (words ? `<div class="words" style="margin-top:12px">${words.split(",").map(w => `<span class="word">${esc(w.trim())}</span>`).join("")}</div>` : "");
  };
  show();
  const w = recWidget($("#rw"), {
    async onDone(take) {
      S.dirty = false;
      w.after.innerHTML = playerHtml(take.blob) + `<div class="rec-hint">Checking…</div>`;
      const fd = new FormData();
      fd.append("audio", take.blob, "mic.wav");
      try {
        const r = await api("/api/mictest", { method: "POST", body: fd });
        w.after.innerHTML = playerHtml(take.blob) + resultHtml(r, false);
      } catch (e) { w.after.innerHTML = `<div class="result bad">${esc(e.message)}</div>`; }
    },
  });
  $("#pnext").onclick = () => { i = (i + 1) % cards.length; show(); w.reset(); };
}

/* ------------------------------------------------------------ recording session */
async function viewRec(spk, n) {
  app.innerHTML = `<div class="spinner"></div>`;
  const d = await api(`/api/slot/${spk}`);
  S.cur = d;
  if (!d.details) { location.hash = `#/slot/${spk}`; return; }
  if (!d.can_edit) { location.hash = `#/slot/${spk}`; return; }
  if (!n) n = (d.cards.find(c => !c.saved) || d.cards[0]).clip_no;
  cleanup = releaseUnlessRecording;
  drawRec(spk, n);
}

function drawRec(spk, n) {
  document.body.classList.remove("recording");
  const d = S.cur;
  const c = d.cards[n - 1];
  const saved = d.cards.filter(x => x.saved).length;
  const quiet = c.room === "quiet";
  app.innerHTML = `
    <button class="back" onclick="location.hash='#/slot/${spk}'">← ${spk} · ${esc(d.personal ? d.personal.name : "")}</button>
    <div class="rec-head"><div class="t">Clip ${n} <small>of 20</small></div><div class="badges">${badges(d.slot)}</div></div>
    <div class="bar ok" style="margin-bottom:10px"><i style="width:${saved * 5}%"></i></div>
    <div class="strip" id="strip">${d.cards.map(x => `<a class="dot ${x.saved ? (x.warnings.length ? "warned" : "saved") : ""} ${x.clip_no === n ? "cur" : ""}" href="#/rec/${spk}/${x.clip_no}">${x.clip_no}</a>`).join("")}</div>
    <div class="rec-layout">
      <div class="prompt">
        <div class="room-banner ${c.room}">${quiet ? "🔇 Quiet room" : "🔊 Real noise, same building: fan on full, open window or corridor"}</div>
        <div class="ph"><b>${esc(c.topic)}</b><span class="cid">${c.card_id}${c.saved ? ` · ✔ saved${c.take > 1 ? ` (take ${c.take})` : ""}` : ""}</span></div>
        <div class="pb">
          <p class="lbl">Words to use</p>
          <div class="words">${c.words.map(w => `<span class="word">${esc(w)}</span>`).join("")}</div>
          ${c.must_say.length ? `<p class="lbl">Must say exactly</p><div class="must">${c.must_say.map(w => `<span class="word">${esc(w)}</span>`).join("")}</div>` : ""}
          <p class="lbl">Situation</p>
          <p class="situation">${esc(c.situation)}</p>
          <div class="howto">${esc(c.instruction)}</div>
          ${c.example ? `<details class="idea" id="idea"><summary>💡 Need an idea? (example)</summary>
            <p>${esc(c.example)}</p><small>Just an idea. Say it your own way, don't read it out. It hides while you record.</small></details>` : ""}
        </div>
      </div>
      <div class="rec-side">
        <div id="rw"></div>
        <div class="navrow">
          <a class="btn light" href="#/rec/${spk}/${Math.max(1, n - 1)}" ${n === 1 ? 'style="visibility:hidden"' : ""}>← Prev</a>
          <a class="btn light" href="#/rec/${spk}/${Math.min(20, n + 1)}" ${n === 20 ? 'style="visibility:hidden"' : ""}>Next →</a>
        </div>
      </div>
    </div>`;
  const cur = $("#strip .cur");
  if (cur) cur.scrollIntoView({ inline: "center", block: "nearest" });
  if (c.saved) {
    setTimeout(() => { const h = $("#recHint"); if (h) h.textContent = "Already saved. Record again to replace it."; }, 0);
  }

  const w = recWidget($("#rw"), {
    onDone(take) {
      w.after.innerHTML = playerHtml(take.blob) + `<div class="navrow"><button class="btn primary" id="saveBtn" type="button">Check & save</button></div>`;
      $("#saveBtn").onclick = () => upload(take, false);
    },
  });

  async function upload(take, force) {
    const fd = new FormData();
    fd.append("audio", take.blob, `clip${n}.wav`);
    fd.append("force", force ? "1" : "0");
    w.after.innerHTML = playerHtml(take.blob) + `<div class="rec-hint">Checking & saving…</div>`;
    let r;
    try { r = await api(`/api/slot/${spk}/clip/${n}`, { method: "POST", body: fd }); } catch (e) {
      w.after.innerHTML = playerHtml(take.blob) + `<div class="result bad"><b>Not saved</b>${esc(e.message)}</div>
        <div class="navrow"><button class="btn primary" id="retry" type="button">Try again</button></div>`;
      $("#retry").onclick = () => upload(take, force);
      return;
    }
    if (!r.saved) {
      w.after.innerHTML = playerHtml(take.blob) + resultHtml(r, false) +
        (r.confirm ? `<div class="navrow"><button class="btn light" id="saveAny" type="button">Save anyway</button></div>` : "");
      if (r.confirm) $("#saveAny").onclick = () => upload(take, true);
      w.hint.textContent = "Tap the red button to record again";
      return;
    }
    S.dirty = false;
    c.saved = true; c.warnings = r.warn; c.take += 1;
    const left = d.cards.filter(x => !x.saved);
    if (!left.length) { toast("All 20 clips saved 🎉", "ok"); return drawDone(spk); }
    toast(r.warn.length ? `Clip ${n} saved (with a warning)` : `Clip ${n} saved ✔`, r.warn.length ? "" : "ok");
    const nxt = left.find(x => x.clip_no > n) || left[0];
    setTimeout(() => { location.hash = `#/rec/${spk}/${nxt.clip_no}`; }, 700);
  }
}

function drawDone(spk) {
  Rec.release();
  const d = S.cur;
  app.innerHTML = `<div class="panel done-hero"><div class="big">🎉</div><h2>All 20 clips saved for ${spk}</h2>
    <p class="sub">Thank ${esc(d.personal ? d.personal.name : "the speaker")}! The clips sync to the private storage within ~2 minutes.</p>
    <div class="actions" style="max-width:420px;margin:16px auto 0"><a class="btn light" href="#/slot/${spk}">Review clips</a><a class="btn primary" href="#/">Back to dashboard</a></div></div>`;
}

render();
