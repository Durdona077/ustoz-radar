/* Ustoz Radar - vanilla JS SPA. No build step. API: see backend/main.py. Demo auth: X-User-Id header. */
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const S = { user: null, users: [], lang: "en", llm: "mock", result: null, tutorHist: {}, test: null };
try { S.lang = localStorage.getItem("ur_lang") || "en"; S.uid = +localStorage.getItem("ur_uid") || 5; } catch (e) { S.uid = 5; }

// ---------------------------------------------------------------- i18n (navigation + key labels; see HANDOFF for remaining work)
const I18N = {
  en: { profile: "Profile", home: "Home", subjects: "Subjects", tutor: "AI Tutor", progress: "Progress", overview: "Overview", alerts: "Interventions", review: "Grading review", children: "Children", school: "School",
    rank: "Rank", score: "Score", growth: "Growth", provisional: "Provisional", today: "Today's learning", recs: "AI recommendations", mastery: "Topic mastery", lessons: "Lessons",
    tests: "Tests", start: "Start", resume: "Resume", completed: "Completed", classes: "Classes", students: "Students", misc: "Misconception radar", ask: "Ask your tutor…", send: "Send" },
  ru: { profile: "Профиль", home: "Главная", subjects: "Предметы", tutor: "ИИ-тьютор", progress: "Прогресс", overview: "Обзор", alerts: "Вмешательства", review: "Проверка оценок", children: "Дети", school: "Школа",
    rank: "Место", score: "Балл", growth: "Рост", provisional: "Предварительно", today: "Сегодня", recs: "Рекомендации ИИ", mastery: "Освоение тем", lessons: "Уроки",
    tests: "Тесты", start: "Начать", resume: "Продолжить", completed: "Завершено", classes: "Классы", students: "Ученики", misc: "Радар заблуждений", ask: "Спросите тьютора…", send: "Отправить" },
  uz: { profile: "Profil", home: "Bosh sahifa", subjects: "Fanlar", tutor: "AI ustoz", progress: "Progress", overview: "Umumiy", alerts: "Aralashuv", review: "Baholarni ko'rish", children: "Farzandlar", school: "Maktab",
    rank: "O'rin", score: "Ball", growth: "O'sish", provisional: "Dastlabki", today: "Bugungi o'quv", recs: "AI tavsiyalari", mastery: "Mavzularni o'zlashtirish", lessons: "Darslar",
    tests: "Testlar", start: "Boshlash", resume: "Davom etish", completed: "Yakunlangan", classes: "Sinflar", students: "O'quvchilar", misc: "Xato tushunchalar radari", ask: "Ustozdan so'rang…", send: "Yuborish" },
};
const t = k => (I18N[S.lang] || I18N.en)[k] || I18N.en[k] || k;
const EXAMPLE_Q = { Math: "What is the sum of roots in Vieta's theorem?", Physics: "Why don't action and reaction forces cancel out?", Biology: "Do plants take their food from the soil?" };
const WEIGHTS = { tests: 40, understanding: 25, growth: 20, assignments: 10, participation: 5 };
const COMP = { tests: "Test results", understanding: "Understanding", growth: "Personal growth", assignments: "Assignments", participation: "Participation" };

// ---------------------------------------------------------------- helpers
async function api(path, method = "GET", body) {
  const r = await fetch("/api" + path, { method, headers: { "Content-Type": "application/json", "X-User-Id": String(S.uid) }, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail || m; } catch (e) { } throw new Error(m); }
  return r.json();
}
function toast(msg) { const el = $("#toast"); el.textContent = msg; el.classList.remove("hidden"); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.add("hidden"), 2600); }
const fmt = d => d ? new Date(d + "Z").toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "";
const pct = v => v == null ? "–" : Math.round(v) + "%";
const bar = (v, dark) => `<div class="bar ${dark ? "dark" : ""}"><i style="width:${Math.max(0, Math.min(100, v || 0))}%"></i></div>`;
const chip = (txt, cls = "") => `<span class="chip ${cls}">${esc(txt)}</span>`;
const ordinal = n => n == null ? "–" : "#" + n;
function radar(labels, values, size = 260) {
  const n = labels.length; if (n < 3) return `<div class="empty small">Not enough topics yet</div>`;
  const c = size / 2, R = size / 2 - 52, pt = (i, r) => [c + r * Math.sin(2 * Math.PI * i / n), c - r * Math.cos(2 * Math.PI * i / n)];
  const ring = k => labels.map((_, i) => pt(i, R * k).join(",")).join(" ");
  const poly = values.map((v, i) => pt(i, R * Math.max(0.02, (v || 0) / 100)).join(",")).join(" ");
  const short = s => s.length > 16 ? s.slice(0, 15) + "…" : s;
  return `<svg viewBox="-50 0 ${size + 100} ${size}" width="100%" style="max-width:${size + 120}px" role="img" aria-label="Radar chart">
    ${[.25, .5, .75, 1].map(k => `<polygon points="${ring(k)}" fill="none" stroke="#E5E7EB"/>`).join("")}
    ${labels.map((_, i) => { const [x, y] = pt(i, R); return `<line x1="${c}" y1="${c}" x2="${x}" y2="${y}" stroke="#E5E7EB"/>`; }).join("")}
    <polygon points="${poly}" fill="rgba(37,99,235,.16)" stroke="#2563EB" stroke-width="2"/>
    ${values.map((v, i) => { const [x, y] = pt(i, R * Math.max(0.02, (v || 0) / 100)); return `<circle cx="${x}" cy="${y}" r="3.5" fill="#2563EB"/>`; }).join("")}
    ${labels.map((l, i) => { const [x, y] = pt(i, R + 22); const a = Math.abs(x - c) < 6 ? "middle" : x > c ? "start" : "end"; return `<text x="${x}" y="${y + 4}" text-anchor="${a}" font-size="10.5" fill="#4B5563">${esc(short(l))}</text>`; }).join("")}
  </svg>`;
}
const ICON = {
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.5 3.6-7 8-7s8 2.5 8 7"/>',
  home: '<path d="M3 11l9-8 9 8v9a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1z"/>', book: '<path d="M4 4h12a3 3 0 013 3v13H7a3 3 0 01-3-3zM4 17a3 3 0 013-3h12"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/>', chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>', users: '<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-4 3-6 7-6s7 2 7 6M17 5a3.5 3.5 0 010 7M22 20c0-3-2-5-5-5.7"/>',
  alert: '<path d="M12 3l10 18H2zM12 10v5M12 18v.5"/>', check: '<path d="M5 12l5 5 9-10"/>', school: '<path d="M2 9l10-5 10 5-10 5zM6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5"/>',
};
const ic = k => `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICON[k]}</svg>`;
const LOGO = `<svg width="28" height="28" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#111827"/><circle cx="16" cy="16" r="9" fill="none" stroke="#fff" stroke-width="2"/><circle cx="16" cy="16" r="4" fill="none" stroke="#fff" stroke-width="2"/><circle cx="21" cy="11" r="2.5" fill="#2563EB"/></svg>`;

// ---------------------------------------------------------------- shell
const NAV = {
  student: [["#/home", "home", "home"], ["#/progress", "progress", "chart"], ["#/tutor", "tutor", "chat"], ["#/profile", "profile", "user"]],
  teacher: [["#/t", "overview", "home"], ["#/t/alerts", "alerts", "alert"], ["#/t/review", "review", "check"], ["#/profile", "profile", "user"]],
  parent: [["#/p", "children", "users"], ["#/profile", "profile", "user"]],
  admin: [["#/a", "school", "school"], ["#/profile", "profile", "user"]],
};
function shell() {
  const u = S.user, items = NAV[u.role] || [], cur = location.hash || "#/";
  const on = h => h === "#/t" ? (cur === "#/t" || cur.startsWith("#/t/class")) : h === "#/home" ? (["#/", "#/home", "#/subject", "#/test", "#/result"].some(x => cur === x || cur.startsWith(x + "/"))) : cur.startsWith(h);
  $("#side").innerHTML = `<div class="brand">${LOGO}Ustoz Radar</div><div class="nav">${items.map(([h, k, i]) => `<a href="${h}" class="${on(h) ? "on" : ""}">${ic(i)}${t(k)}</a>`).join("")}</div>
    <a class="side-foot who" href="#/profile">${av(u.id, 40)}<div style="min-width:0"><b>${esc(u.name)}</b>${u.role}</div></a><div class="xs ai-note">AI: ${S.llm === "gemini" ? "Gemini" : "offline demo mode"}</div>`;
  $("#bottom").innerHTML = items.map(([h, k, i]) => `<a href="${h}" class="${on(h) ? "on" : ""}">${ic(i)}${t(k)}</a>`).join("");
  const roleOrder = { student: 0, teacher: 1, parent: 2, admin: 3 };
  const opts = [...S.users].sort((a, b) => roleOrder[a.role] - roleOrder[b.role]).map(x => `<option value="${x.id}" ${x.id === S.uid ? "selected" : ""}>${esc(x.name)} · ${x.role}</option>`).join("");
  $("#top").innerHTML = `<div class="row"><span class="xs mute">Demo user</span><select id="who" aria-label="Switch demo user">${opts}</select></div>
    <div class="row"><select id="lang" aria-label="Language">${["uz", "ru", "en"].map(l => `<option value="${l}" ${S.lang === l ? "selected" : ""}>${l.toUpperCase()}</option>`).join("")}</select>
    <button class="btn ghost sm" id="bell" aria-label="Notifications">Notifications</button></div>`;
  $("#who").onchange = e => { S.uid = +e.target.value; try { localStorage.setItem("ur_uid", S.uid); } catch (x) { } S.user = S.users.find(x => x.id === S.uid); S.tutorHist = {}; location.hash = home(S.user.role); boot(true); };
  $("#lang").onchange = e => { S.lang = e.target.value; try { localStorage.setItem("ur_lang", S.lang); } catch (x) { } route(); };
  $("#bell").onclick = async () => { const n = await api("/notifications"); openDrawer(`<h2>Notifications</h2>${n.length ? `<div class="list">${n.map(x => `<div><div class="small">${esc(x.text)}</div><div class="xs mute">${fmt(x.created)}</div></div>`).join("")}</div>` : `<div class="empty">Nothing yet</div>`}`); };
}
const home = r => ({ student: "#/home", teacher: "#/t", parent: "#/p", admin: "#/a" }[r]);
function openDrawer(html) { const d = $("#drawer"); d.innerHTML = `<div class="row sb" style="margin-bottom:14px"><span></span><button class="btn ghost sm" id="dx">Close</button></div>${html}`; d.classList.remove("hidden"); $("#dx").onclick = closeDrawer; }
function closeDrawer() { $("#drawer").classList.add("hidden"); }
const view = html => { $("#view").innerHTML = html; window.scrollTo(0, 0); };
const loading = () => view(`<div class="empty">Loading…</div>`);

// ---------------------------------------------------------------- reusable pieces
function rankCard(p, rank, size) {
  const miss = (p.missing || []).map(m => COMP[m]).join(", ");
  return `<div class="card"><div class="label">${t("rank")}</div><div class="row" style="align-items:baseline;gap:8px"><span class="stat">${ordinal(rank)}</span><span class="mute">of ${size}</span>
    ${p.provisional ? chip(t("provisional"), "warn") : ""}</div>
    <div class="small mute" style="margin-top:6px">${p.provisional ? `Evidence ${p.completeness}% · missing: ${esc(miss)}. Weights re-balanced.` : "All five components have evidence."}</div></div>`;
}
function breakdown(p) {
  const u = p.understanding_sources || {};
  return `<div class="card"><h2>How your score is built</h2><table><tr><th>Component</th><th>Weight</th><th>Score</th><th style="width:30%"></th></tr>
   ${Object.keys(WEIGHTS).map(k => `<tr><td>${COMP[k]}</td><td class="mute">${WEIGHTS[k]}%</td><td class="mono"><b>${pct(p.components[k])}</b></td><td>${p.components[k] == null ? chip("no evidence", "warn") : bar(p.components[k])}</td></tr>`).join("")}</table>
   <hr><div class="small mute">Understanding = tests ${pct(u.tests)} (40%) · assignments ${pct(u.assignments)} (25%) · AI checks ${pct(u.tutor)} (25%) · teacher rubric ${pct(u.observations)} (10%).
   ${p.growth_pct != null ? `Growth vs previous result: <b>${p.growth_pct > 0 ? "+" : ""}${p.growth_pct}%</b>.` : ""}</div></div>`;
}

// ---------------------------------------------------------------- STUDENT
async function practice(cs) { try { const r = await api("/student/practice/" + cs, "POST"); location.hash = "#/test/" + r.test_id; } catch (e) { toast(e.message); } }

async function vSubject(cs) {
  loading(); const d = await api("/student/subject/" + cs);
  const topics = Object.keys(d.mastery), vals = topics.map(k => d.mastery[k].mastery);
  view(`<div class="row sb wrap"><div><div class="label">${esc(d.info.class_name)}</div><h1>${esc(d.info.subject)}</h1></div><div class="row"><a class="btn blue" href="#/progress/${cs}">Progress report</a><a class="btn ghost" href="#/tutor/${cs}">${t("tutor")}</a><button class="btn ghost" id="prac">Practice weak topics</button></div></div>
   <div class="grid g3" style="margin:16px 0">${rankCard(d.progress, d.rank, d.class_size)}<div class="card"><div class="label">Overall score</div><div class="stat">${pct(d.progress.overall)}</div><div class="small mute" style="margin-top:6px">Latest attempts count toward ranking.</div></div>
   <div class="card"><div class="label">${t("growth")}</div><div class="stat">${d.progress.growth_pct == null ? "–" : (d.progress.growth_pct > 0 ? "+" : "") + d.progress.growth_pct + "%"}</div><div class="small mute" style="margin-top:6px">vs previous result in ${esc(d.info.subject)}.</div></div></div>
   <div class="grid g2"><div class="stack">${breakdown(d.progress)}
   <div class="card"><h2>${t("tests")}</h2>${d.tests.map(x => `<div class="tl"><span class="dot ${x.state === "available" ? "blue" : "dark"}"></span><div style="flex:1"><b>${esc(x.title)}</b><div class="xs mute">${x.kind === "practice" ? "Practice · does not affect ranking" : x.kind === "baseline" ? "Baseline" : "Official · " + x.difficulty} ${x.time_limit_min ? "· " + x.time_limit_min + " min" : ""} · attempts ${x.attempts_used}/${x.max_attempts}</div></div>
     ${x.state === "available" ? `<a class="btn blue sm" href="#/test/${x.id}">${t("start")}</a>` : chip(x.state)}</div>`).join("") || `<div class="empty">No tests yet.</div>`}</div></div>
   <div class="stack"><div class="card"><h2>${t("mastery")}</h2><div style="display:flex;justify-content:center">${radar(topics, vals)}</div>
     ${topics.map(k => `<div style="margin:8px 0"><div class="row sb small"><span>${esc(k)}</span><b class="mono">${pct(d.mastery[k].mastery)}</b></div>${bar(d.mastery[k].mastery)}</div>`).join("")}</div>
   <div class="card"><h2>${t("lessons")}</h2>${d.materials.map(m => `<details style="padding:8px 0;border-bottom:1px solid var(--line)"><summary><b>${esc(m.title)}</b> <span class="xs mute">v${m.version}</span></summary><p class="small" style="margin-top:8px">${esc(m.content)}</p><a class="small" href="#/tutor/${cs}" data-ask="${esc("Explain " + m.topic)}">Ask the tutor about this →</a></details>`).join("")}</div></div></div>`);
  $("#prac").onclick = () => practice(cs);
  document.querySelectorAll("[data-ask]").forEach(a => a.onclick = () => { S.prefill = a.dataset.ask; });
}

// ---- AI tutor
async function vTutor(cs) {
  const d = await api("/student/dashboard"); cs = cs || d.subjects[0].id;
  const hist = S.tutorHist[cs] = S.tutorHist[cs] || [];
  view(`<div class="row sb wrap"><div><h1>${t("tutor")}</h1><p class="mute small">Socratic: guides you with questions. Prioritises your teacher's materials and tells you when it uses general knowledge.</p></div>
   <select id="tsub">${d.subjects.map(s => `<option value="${s.id}" ${s.id === cs ? "selected" : ""}>${esc(s.subject)} · ${esc(s.class_name)}</option>`).join("")}</select></div>
   <div class="card"><div class="chat" id="chat">${hist.length ? "" : `<div class="msg t">Hi! Ask me anything about this subject. Try: <i>"${esc(EXAMPLE_Q[(d.subjects.find(x => x.id === cs) || {}).subject] || "Explain a topic from the lesson")}"</i></div>`}</div>
   <div class="row" style="margin-top:12px"><input type="text" id="tin" placeholder="${t("ask")}" aria-label="Message"><button class="btn blue" id="tsend">${t("send")}</button></div></div>`);
  const chat = $("#chat"), add = (cls, html) => { const el = document.createElement("div"); el.className = "msg " + cls; el.innerHTML = html; chat.appendChild(el); chat.scrollTop = chat.scrollHeight; return el; };
  hist.forEach(h => add(h.role === "student" ? "s" : "t", esc(h.content) + (h.src ? `<div class="xs mute" style="margin-top:6px">${h.src}</div>` : "")));
  $("#tsub").onchange = e => { location.hash = "#/tutor/" + e.target.value; };
  const send = async () => {
    const inp = $("#tin"), m = inp.value.trim(); if (!m) return; inp.value = ""; add("s", esc(m)); hist.push({ role: "student", content: m });
    const wait = add("t", "…");
    try {
      const r = await api("/tutor/chat", "POST", { cs_id: cs, message: m, lang: S.lang, history: hist.slice(-8).map(h => ({ role: h.role, content: h.content })) });
      const src = r.source === "material" ? "Based on your teacher's material" + (r.topic ? " · " + r.topic : "") : "General knowledge (not from your teacher's material)";
      wait.innerHTML = esc(r.reply) + `<div class="xs mute" style="margin-top:6px">${esc(src)}</div>`; hist.push({ role: "tutor", content: r.reply, src });
      if (r.check) {
        const c = add("t", `<div class="label">Understanding check</div><div class="small">${esc(r.check.question)}</div><textarea style="margin:8px 0;min-height:60px;background:#fff"></textarea><button class="btn blue sm">Check my understanding</button><div class="small" style="margin-top:8px"></div>`);
        c.querySelector("button").onclick = async () => {
          const a = c.querySelector("textarea").value.trim(); if (!a) return;
          const j = await api("/tutor/check", "POST", { cs_id: cs, topic: r.check.topic, question: r.check.question, answer: a });
          c.querySelector("div.small").innerHTML = (j.passed ? `<span class="good">Understood.</span> ` : `<span class="badtxt">Not yet.</span> `) + esc(j.feedback) + `<div class="xs mute">Recorded as understanding evidence.</div>`;
        };
      }
    } catch (e) { wait.textContent = "Error: " + e.message; }
  };
  $("#tsend").onclick = send; $("#tin").onkeydown = e => { if (e.key === "Enter") send(); };
  if (S.prefill) { $("#tin").value = S.prefill; S.prefill = null; }
}

// ---- test taking
async function vTest(tid) {
  loading(); let d;
  try { d = await api(`/tests/${tid}/start`, "POST"); } catch (e) { return view(`<div class="card empty">${esc(e.message)}<br><br><a class="btn ghost" href="#/home">Back</a></div>`); }
  const ans = { ...d.saved }, skew = Date.now() - 0, remainingAtLoad = d.deadline ? (Date.parse(d.deadline) - Date.parse(d.server_time)) : null, t0 = Date.now();
  const qHtml = (q, i) => `<div class="card" style="margin-bottom:14px"><div class="row sb"><div class="label">Question ${i + 1} · ${esc(q.topic)}</div><span class="xs mute">${q.points} pt</span></div><p><b>${esc(q.text)}</b></p>
    ${q.options ? q.options.map(o => `<label class="opt ${ans[q.id] === o ? "sel" : ""}"><input type="radio" name="q${q.id}" value="${esc(o)}" ${ans[q.id] === o ? "checked" : ""}><span>${esc(o)}</span></label>`).join("")
      : q.qtype === "written" ? `<textarea data-q="${q.id}" placeholder="Write your explanation…">${esc(ans[q.id] || "")}</textarea>` : `<input type="text" data-q="${q.id}" value="${esc(ans[q.id] || "")}" placeholder="Your answer">`}</div>`;
  view(`<div class="row sb wrap" style="position:sticky;top:0;background:#fff;padding:10px 0;z-index:5;border-bottom:1px solid var(--line);margin-bottom:16px"><div><h1 style="font-size:20px">${esc(d.test.title)}</h1><span class="xs mute">${d.test.kind === "practice" ? "Practice — does not affect ranking" : "Official · " + d.test.difficulty} · answers save automatically</span></div>
    <div class="row">${remainingAtLoad != null ? `<span class="timer" id="timer"></span>` : chip("Untimed")}<span class="xs mute" id="saved"></span><button class="btn blue" id="submit">Submit</button></div></div>${d.questions.map(qHtml).join("")}`);
  let timer; const save = () => { clearTimeout(timer); timer = setTimeout(async () => { try { await api(`/tests/${tid}/save`, "POST", { answers: ans }); $("#saved").textContent = "Saved ✓"; } catch (e) { $("#saved").textContent = "Offline — will retry"; } }, 500); };
  document.querySelectorAll('input[type=radio]').forEach(r => r.onchange = () => { const q = +r.name.slice(1); ans[q] = r.value; document.querySelectorAll(`input[name="q${q}"]`).forEach(x => x.closest(".opt").classList.toggle("sel", x.checked)); save(); });
  document.querySelectorAll("[data-q]").forEach(el => el.oninput = () => { ans[el.dataset.q] = el.value; save(); });
  let done = false; const submit = async () => {
    if (done) return; done = true; clearInterval(tick);
    try { S.result = await api(`/tests/${tid}/submit`, "POST", { answers: ans }); S.result.title = d.test.title; location.hash = "#/result"; } catch (e) { done = false; toast(e.message); }
  };
  $("#submit").onclick = () => { const left = d.questions.filter(q => !ans[q.id]).length; if (left && !confirm(`${left} question(s) unanswered. Submit anyway?`)) return; submit(); };
  const tick = setInterval(() => {
    if (!$("#timer")) { clearInterval(tick); return; }
    const rem = remainingAtLoad - (Date.now() - t0); const s = Math.max(0, Math.floor(rem / 1000));
    $("#timer").textContent = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; $("#timer").classList.toggle("low", s < 60);
    if (rem <= 0) { toast("Time is up — submitting"); submit(); }
  }, 500);
}
function vResult() {
  const r = S.result; if (!r) { location.hash = "#/home"; return; }
  view(`<div class="hero"><div><div class="mute small">${esc(r.title)}</div><div class="stat" style="font-size:52px">${pct(r.score_pct)}</div><div class="mute">${r.counts_for_ranking ? "Counts toward your class ranking (latest attempt)" : "Practice — does not affect ranking"}</div></div><a class="btn blue" href="#/home">Back to home</a></div>
   <div class="grid g21" style="margin-top:20px"><div class="card"><h2>Your answers</h2>${r.review.map(x => `<div class="list"><div><div class="row sb"><div class="small"><b>${esc(x.question)}</b></div>${x.score >= 1 ? chip("Correct", "blue") : x.score > 0 ? chip("Partial " + Math.round(x.score * 100) + "%", "warn") : chip("Incorrect", "bad")}</div>
     <div class="small mute" style="margin-top:4px">Your answer: ${esc(x.your_answer || "—")}${x.score < 1 && x.qtype !== "written" ? ` · Correct: <b>${esc(x.correct_answer)}</b>` : ""}</div>
     ${x.feedback || x.explanation ? `<div class="small" style="margin-top:4px">${esc(x.feedback || x.explanation)}</div>` : ""}
     ${x.flagged ? `<div class="xs" style="margin-top:6px">${chip("AI unsure — flagged for teacher review", "warn")}</div>` : ""}
     ${x.qtype === "written" ? `<button class="btn ghost sm" data-ch="${x.answer_id}" style="margin-top:8px">I disagree — request teacher review</button>` : ""}</div></div>`).join("")}</div>
   <div class="stack"><div class="card"><h2>Weak topics</h2>${r.weak_topics.length ? r.weak_topics.map(w => chip(w, "bad")).join(" ") : `<div class="small mute">None — great work.</div>`}</div>
   ${r.recommendations.length ? `<div class="card"><h2>Recommended next</h2>${r.recommendations.map(x => `<p class="small">• ${esc(x)}</p>`).join("")}</div>` : ""}</div></div>`);
  document.querySelectorAll("[data-ch]").forEach(b => b.onclick = async () => { await api(`/answers/${b.dataset.ch}/challenge`, "POST"); b.textContent = "Sent to teacher ✓"; b.disabled = true; });
}

// ---------------------------------------------------------------- TEACHER
async function vClass(cs, tab = "insights") {
  loading(); const [d, mis] = await Promise.all([api("/teacher/class/" + cs), api("/teacher/misconceptions/" + cs)]);
  const tabs = [["insights", "Insights"], ["students", t("students")], ["misc", t("misc")], ["materials", "Materials"], ["tests", t("tests")]];
  const topics = Object.keys(d.topic_mastery);
  const grp = g => ({ advanced: chip("Advanced", "blue"), progressing: chip("Progressing"), needs_support: chip("Needs support", "bad") }[g]);
  let body = "";
  if (tab === "insights") body = await teacherInsights(cs);
  if (tab === "students") body = `<div class="grid g21"><div class="card"><div class="row sb"><h2>Class table</h2><span class="xs mute">Click a student for details & rubric observation</span></div><table><tr><th>#</th><th>Student</th><th>Score</th><th>Components (T·U·G·A·P)</th><th>Group</th></tr>
     ${d.table.map(r => `<tr class="click" data-sid="${r.student_id}"><td class="mono"><b>${r.rank}</b></td><td><span class="row" style="gap:10px">${av(r.student_id, 28)}${esc(r.name)}</span> ${r.provisional ? chip("prov.", "warn") : ""}</td><td class="mono"><b>${pct(r.overall)}</b></td>
       <td class="xs mono mute">${["tests", "understanding", "growth", "assignments", "participation"].map(k => r.components[k] == null ? "–" : Math.round(r.components[k])).join(" · ")}</td><td>${grp(r.group)}</td></tr>`).join("")}</table></div>
     <div class="stack"><div class="card"><h2>${t("mastery")}</h2><div style="display:flex;justify-content:center">${radar(topics, topics.map(k => d.topic_mastery[k]))}</div></div>
     <div class="card"><h2>Parallel classes</h2>${d.parallel.map(p => `<div class="row sb small" style="padding:4px 0"><span>${esc(p.class)} ${p.cs_id === cs ? chip("this class", "blue") : ""}</span><b class="mono">${pct(p.average)}</b></div>${bar(p.average)}`).join("")}<div class="xs mute" style="margin-top:8px">Aggregates only — no individual identities.</div></div>
     <div class="card"><h2>AI teaching recommendations</h2>${d.recommendations.map(r => `<p class="small">• ${esc(r)}</p>`).join("")}${d.tutor_summary.length ? `<hr><div class="label">AI tutor activity (summary — chats stay private)</div>${d.tutor_summary.map(x => `<div class="small">${esc(x.topic)} · ${x.questions} questions · ${x.students} student(s)</div>`).join("")}` : ""}</div></div></div>`;
  if (tab === "misc") body = `<p class="mute small">The AI links wrong answers to specific misconceptions. A single wrong answer is never enough: <b>confirmed</b> needs repeated evidence or a failed tutor check.</p>
     ${mis.length ? mis.map(m => `<div class="card" style="margin-bottom:12px"><div class="row sb wrap"><div><div class="label">${esc(m.topic)}</div><h2 style="margin:0">${esc(m.label)}</h2></div>
       <div class="right"><div class="stat">${m.affected}<span class="mute" style="font-size:16px"> / ${m.class_size}</span></div><div class="xs mute">students · ${m.confirmed} confirmed</div></div></div>${bar(m.affected / m.class_size * 100)}
       ${m.hint ? `<p class="small" style="margin-top:10px"><b>Teaching tip:</b> ${esc(m.hint)}</p>` : ""}
       <div class="row wrap" style="margin-top:8px">${m.students.map(s => chip(s.name.split(" ")[0] + (s.status === "confirmed" ? " ✓" : " ?"), s.status === "confirmed" ? "blue" : "")).join("")}</div>
       <button class="btn blue sm" style="margin-top:12px" data-rem="${esc(m.label)}">Assign targeted practice to ${m.affected} student(s)</button></div>`).join("") : `<div class="empty">No misconceptions detected yet.</div>`}`;
  if (tab === "materials") body = `<div class="grid g21"><div class="card"><h2>Teaching library</h2><table><tr><th>Topic</th><th>Version</th><th>Status</th><th></th></tr>${d.materials.map(m => `<tr><td>${esc(m.topic)}</td><td>v${m.version}</td><td>${m.approved ? chip("Live for students", "blue") : chip("Needs your approval", "warn")}</td><td class="right">${m.approved ? "" : `<button class="btn sm" data-appr="${m.id}">Approve</button>`}</td></tr>`).join("")}</table></div>
     <div class="card"><h2>Upload / update material</h2><div class="stack"><input type="text" id="mt" placeholder="Topic (existing topic creates a new version)" list="tl"><datalist id="tl">${[...new Set(d.materials.map(m => m.topic))].map(x => `<option value="${esc(x)}">`).join("")}</datalist><textarea id="mc" placeholder="Paste lesson text…"></textarea><button class="btn blue" id="mup">Upload new version</button><p class="xs mute">AI-processed content stays hidden from students until you approve it. Old versions are kept for history.</p></div></div></div>`;
  if (tab === "tests") body = `<div class="row sb" style="margin-bottom:12px"><h2 style="margin:0">Official tests</h2><button class="btn blue" id="newtest">Create test with AI</button></div><div class="card"><table><tr><th>Title</th><th>Type</th><th>Difficulty</th><th>Due</th></tr>${d.tests.map(x => `<tr><td>${esc(x.title)}</td><td>${chip(x.kind)}</td><td>${x.kind === "official" ? esc(x.difficulty) + " (×" + ({ easy: 1, medium: 2, hard: 3 }[x.difficulty]) + ")" : "–"}</td><td class="small mute">${fmt(x.due)}</td></tr>`).join("")}</table></div>`;
  view(`<div class="row sb wrap"><div><div class="label"><a href="#/t">← Overview</a></div><h1>${esc(d.subject)}</h1></div></div><div class="tabs">${tabs.map(([k, l]) => `<a href="#/t/class/${cs}/${k}" class="${tab === k ? "on" : ""}">${l}${k === "misc" && mis.length ? " (" + mis.length + ")" : ""}</a>`).join("")}</div>${body}`);
  document.querySelectorAll("[data-sid]").forEach(tr => tr.onclick = () => studentDrawer(+tr.dataset.sid, cs));
  document.querySelectorAll("[data-rem]").forEach(b => b.onclick = async () => { b.disabled = true; const r = await api("/teacher/remedial", "POST", { cs_id: cs, label: b.dataset.rem }); toast(`Practice assigned to ${r.assigned} student(s)`); b.textContent = "Assigned ✓"; });
  document.querySelectorAll("[data-appr]").forEach(b => b.onclick = async () => { await api(`/teacher/material/${b.dataset.appr}/approve`, "POST"); toast("Approved — students can see it now"); vClass(cs, "materials"); });
  if ($("#mup")) $("#mup").onclick = async () => { const tp = $("#mt").value.trim(), c = $("#mc").value.trim(); if (!tp || !c) return toast("Topic and text required"); await api("/teacher/material", "POST", { cs_id: cs, topic: tp, content: c }); toast("Uploaded as new version — awaiting approval"); vClass(cs, "materials"); };
  if ($("#newtest")) $("#newtest").onclick = () => vCreateTest(cs, d);
  animateCharts();
}
async function studentDrawer(sid, cs) {
  const d = await api(`/teacher/student/${sid}/${cs}`), p = d.progress, topics = Object.keys(d.mastery);
  openDrawer(`<div class="row" style="gap:14px;margin-bottom:6px">${av(sid, 56)}<h1 style="font-size:20px;margin:0">${esc(d.name)}</h1></div><div class="row wrap" style="margin:8px 0 14px">${chip("Score " + pct(p.overall), "dark")}${p.provisional ? chip("Provisional · " + p.completeness + "% evidence", "warn") : ""}${p.growth_pct != null ? chip((p.growth_pct > 0 ? "+" : "") + p.growth_pct + "% growth") : ""}</div>
   ${Object.keys(WEIGHTS).map(k => `<div style="margin:8px 0"><div class="row sb small"><span>${COMP[k]} <span class="mute">${WEIGHTS[k]}%</span></span><b class="mono">${pct(p.components[k])}</b></div>${bar(p.components[k])}</div>`).join("")}
   <hr><div class="label">Topic mastery</div><div style="display:flex;justify-content:center">${radar(topics, topics.map(k => d.mastery[k].mastery), 240)}</div>
   <hr><div class="label">Add rubric observation (school-wide 4-level rubric)</div><div class="row"><select id="lvl"><option value="1">1 · Beginning</option><option value="2">2 · Developing</option><option value="3" selected>3 · Proficient</option><option value="4">4 · Advanced</option></select><button class="btn blue sm" id="obs">Record</button></div>
   <div class="xs mute" style="margin-top:6px">${d.observations.length} observation(s) recorded. Ranking updates in real time.</div>`);
  $("#obs").onclick = async () => { await api("/teacher/observation", "POST", { student_id: sid, cs_id: cs, level: +$("#lvl").value }); toast("Observation recorded"); closeDrawer(); vClass(cs, "students"); };
}

// ---- AI test creation wizard
async function vCreateTest(cs, cd) {
  const topics = [...new Set(cd.materials.map(m => m.topic))]; let qs = [], diff = "medium";
  const step1 = () => view(`<div class="label"><a href="#/t/class/${cs}/tests">← Tests</a></div><h1>Create official test</h1><p class="mute">AI drafts from your materials → you edit → preview as a student → publish.</p>
    <div class="card stack" style="max-width:640px"><div><div class="label">Topics</div>${topics.map(x => `<label class="opt"><input type="checkbox" value="${esc(x)}" checked><span>${esc(x)}</span></label>`).join("")}</div>
    <div class="row"><div style="flex:1"><div class="label">Number of questions</div><input type="number" id="nq" value="8" min="3" max="20"></div><div style="flex:1"><div class="label">Language</div><select id="ql" style="width:100%"><option value="en">English</option><option value="ru">Русский</option><option value="uz">O'zbekcha</option></select></div></div>
    <button class="btn blue" id="gen">Generate draft with AI</button></div>`);
  const step2 = () => view(`<div class="label"><a href="#/t/class/${cs}/tests">← Tests</a></div><div class="row sb wrap"><div><h1>Review draft</h1><span class="xs mute">${chip(qs.length + " questions")} Edit, remove or reorder. Nothing is visible to students until you publish.</span></div><button class="btn ghost" id="back">← Topics</button></div>
    <div class="grid g21" style="margin-top:14px"><div>${qs.map((q, i) => `<div class="card" style="margin-bottom:10px"><div class="row sb"><span class="chip">${q.qtype} · ${esc(q.topic)} · ${q.points} pt</span><div class="row"><button class="btn ghost sm" data-up="${i}" aria-label="Move up">↑</button><button class="btn ghost sm" data-down="${i}" aria-label="Move down">↓</button><button class="btn ghost sm" data-del="${i}">Remove</button></div></div>
      <textarea data-edit="${i}" style="min-height:56px;margin:8px 0">${esc(q.text)}</textarea>${q.options ? `<div class="small mute">Options: ${q.options.map(o => o === q.answer ? `<b class="good">${esc(o)}</b>` : esc(o)).join(" · ")}</div>` : `<div class="small mute">Reference answer: <b>${esc(q.answer)}</b></div>`}</div>`).join("")}</div>
    <div class="card stack" style="align-self:start"><h2>Publish settings</h2><div><div class="label">Title</div><input type="text" id="tt" value="${esc(cd.subject)} Test"></div>
      <div><div class="label">Difficulty ${chip("AI suggests: " + diff, "blue")}</div><select id="td" style="width:100%"><option value="easy">Easy (×1)</option><option value="medium">Medium (×2)</option><option value="hard">Hard (×3)</option></select></div>
      <div class="row"><div style="flex:1"><div class="label">Time limit (min)</div><input type="number" id="tm" value="20"></div><div style="flex:1"><div class="label">Attempts</div><input type="number" id="ta" value="1" min="1"></div></div>
      <div><div class="label">Available</div><select id="ts" style="width:100%"><option value="1">Now</option><option value="0">Tomorrow (scheduled)</option></select></div>
      <div class="row"><button class="btn ghost" id="prev">Preview as student</button><button class="btn blue" id="pub">Publish</button></div></div></div>`);
  step1();
  $("#view").onclick = async e => {
    const g = e.target.closest("button"); if (!g) return;
    if (g.id === "gen") { const sel = [...document.querySelectorAll('input[type=checkbox]:checked')].map(x => x.value); if (!sel.length) return toast("Pick at least one topic"); g.disabled = true; g.textContent = "Drafting…";
      const r = await api("/teacher/tests/draft", "POST", { cs_id: cs, topics: sel, n: +$("#nq").value, lang: $("#ql").value }); qs = r.questions; diff = r.suggested_difficulty; step2(); $("#td").value = diff; }
    else if (g.id === "back") step1();
    else if (g.dataset.del != null) { qs.splice(+g.dataset.del, 1); step2(); $("#td").value = diff; }
    else if (g.dataset.up != null) { const i = +g.dataset.up; if (i > 0) { [qs[i - 1], qs[i]] = [qs[i], qs[i - 1]]; step2(); $("#td").value = diff; } }
    else if (g.dataset.down != null) { const i = +g.dataset.down; if (i < qs.length - 1) { [qs[i + 1], qs[i]] = [qs[i], qs[i + 1]]; step2(); $("#td").value = diff; } }
    else if (g.id === "prev") openDrawer(`<div class="label">Student preview</div><h2>${esc($("#tt").value)}</h2>${qs.map((q, i) => `<div class="card" style="margin-bottom:10px"><div class="label">Question ${i + 1}</div><p><b>${esc(q.text)}</b></p>${q.options ? q.options.map(o => `<div class="opt"><input type="radio" disabled><span>${esc(o)}</span></div>`).join("") : `<textarea disabled></textarea>`}</div>`).join("")}`);
    else if (g.id === "pub") { if (!qs.length) return toast("No questions"); const body = { cs_id: cs, title: $("#tt").value, difficulty: $("#td").value, questions: qs, time_limit_min: +$("#tm").value || null, max_attempts: +$("#ta").value || 1, start_now: $("#ts").value === "1" }; await api("/teacher/tests/publish", "POST", body); toast("Published — students notified"); location.hash = `#/t/class/${cs}/tests`; }
  };
  $("#view").oninput = e => { const i = e.target.dataset && e.target.dataset.edit; if (i != null && qs[i]) qs[i].text = e.target.value; };
}
async function vAlerts() {
  loading(); const a = await api("/teacher/alerts");
  view(`<h1>${t("alerts")}</h1><p class="mute">AI detects repeated mistakes, declining performance and persistent weak topics. Every alert shows its evidence.</p>
   ${a.length ? a.map((x, i) => `<div class="card" style="margin-bottom:12px"><div class="row sb wrap"><div><div class="label">${esc(x.student)}</div><h2 style="margin:0">${esc(x.summary)}</h2></div>${chip(x.status, x.status === "confirmed" ? "bad" : "warn")}</div>
     <div class="small" style="margin:10px 0"><b>Evidence</b><ul style="margin:4px 0 0 18px;padding:0">${x.evidence.map(e => `<li>${esc(e)}</li>`).join("")}</ul></div><div class="small"><b>Recommended action:</b> ${esc(x.action)}</div>
     ${x.tracking.length ? `<div class="xs mute" style="margin-top:8px">Assigned practice: ${x.tracking.map(tr => `${esc(tr.topic || "mixed")} → ${tr.result != null ? pct(tr.result) + " result" : "not completed yet"}`).join(" · ")}</div>` : ""}
     <button class="btn blue sm" style="margin-top:10px" data-iv="${i}">Assign targeted practice</button></div>`).join("") : `<div class="card empty">No students need attention. 🎉</div>`}`);
  document.querySelectorAll("[data-iv]").forEach(b => b.onclick = async () => { const x = a[+b.dataset.iv]; await api("/teacher/intervene", "POST", { student_id: x.student_id, cs_id: x.cs_id, topic: x.topic }); toast("Practice assigned and tracked automatically"); b.textContent = "Assigned ✓"; b.disabled = true; });
}
async function vReview() {
  loading(); const f = await api("/teacher/flagged");
  view(`<h1>${t("review")}</h1><p class="mute">AI grades written answers and flags low-confidence or challenged ones. Your decision is final and updates rankings instantly.</p>
  ${f.length ? f.map(x => `<div class="card" style="margin-bottom:12px"><div class="row sb"><div class="label">${esc(x.student)} · ${esc(x.test)}</div>${chip(x.status === "challenged" ? "Student challenged" : "AI unsure (" + Math.round((x.ai_confidence || 0) * 100) + "%)", "warn")}</div>
    <p><b>${esc(x.question)}</b></p><p class="small"><span class="mute">Student answer:</span> ${esc(x.answer || "—")}</p><p class="small"><span class="mute">Reference:</span> ${esc(x.reference)}</p><p class="small"><span class="mute">AI score ${Math.round(x.correct * 100)}% —</span> ${esc(x.feedback)}</p>
    <div class="row wrap">${[0, 0.33, 0.67, 1].map(v => `<button class="btn ${v === Math.round(x.correct * 100) / 100 ? "" : "ghost"} sm" data-rv="${x.id}" data-sc="${v}">${Math.round(v * 100)}%</button>`).join("")}</div></div>`).join("") : `<div class="card empty">Nothing to review.</div>`}`);
  document.querySelectorAll("[data-rv]").forEach(b => b.onclick = async () => { await api(`/teacher/review/${b.dataset.rv}`, "POST", { score: +b.dataset.sc }); toast("Grade saved — ranking updated"); vReview(); });
}

// ---------------------------------------------------------------- PARENT / ADMIN
async function vParent() {
  loading(); const d = await api("/parent/dashboard");
  view(`<h1>${t("children")}</h1><p class="mute">A summary of your child's progress. Private AI tutor conversations are not shown.</p>
  ${d.children.map(k => `<h2 style="margin-top:18px">${esc(k.name)}</h2><div class="grid g2">${k.subjects.map(s => `<div class="card"><div class="row sb"><h2 style="margin:0">${esc(s.subject)}</h2><div class="stat">${pct(s.overall)}</div></div>
    <div class="row wrap" style="margin:10px 0">${s.provisional ? chip(t("provisional"), "warn") : ""}${s.growth_pct != null ? chip((s.growth_pct > 0 ? "+" : "") + s.growth_pct + "% growth") : ""}</div>
    ${s.strengths.length ? `<div class="small"><b>Strengths:</b> ${s.strengths.map(esc).join(", ")}</div>` : ""}${s.weak.length ? `<div class="small"><b>To improve:</b> ${s.weak.map(esc).join(", ")}</div>` : ""}
    <button class="btn ghost sm" style="margin-top:12px" data-ct="${s.teacher_id}" data-tn="${esc(s.teacher)}">Contact ${esc(s.teacher)}</button></div>`).join("")}</div>`).join("")}
  <div class="card" style="margin-top:18px"><h2>Notifications</h2>${d.notifications.map(n => `<div class="small" style="padding:5px 0;border-bottom:1px solid var(--line)">${esc(n.text)} <span class="xs mute">${fmt(n.created)}</span></div>`).join("") || `<div class="empty">None yet</div>`}</div>`);
  document.querySelectorAll("[data-ct]").forEach(b => b.onclick = () => { openDrawer(`<h2>Request a meeting with ${esc(b.dataset.tn)}</h2><textarea id="cm" placeholder="Short message"></textarea><button class="btn blue" id="cs" style="margin-top:10px">Send request</button>`); $("#cs").onclick = async () => { await api("/parent/contact", "POST", { teacher_id: +b.dataset.ct, message: $("#cm").value || "Please contact me" }); closeDrawer(); toast("Request sent"); }; });
}
async function vAdmin() {
  loading(); const d = await api("/admin/overview");
  view(`<h1>${t("school")}</h1><p class="mute">School-wide academic performance, teacher activity and operations.</p>
  <div class="grid g4" style="margin:12px 0">${[["Students", d.counts.student], ["Teachers", d.counts.teacher], ["Parents", d.counts.parent], ["Classes", d.classes.length]].map(([l, v]) => `<div class="card"><div class="label">${l}</div><div class="stat">${v}</div></div>`).join("")}</div>
  <div class="card"><h2>Classes</h2><table><tr><th>Class</th><th>Subject</th><th>Teacher</th><th>Average</th><th>Needs support</th><th>Alerts</th><th>Provisional</th><th>Weakest topic</th></tr>
   ${d.classes.map(c => `<tr><td><b>${esc(c.class_name)}</b></td><td>${esc(c.subject)}</td><td>${esc(c.teacher)}</td><td class="mono"><b>${pct(c.average)}</b></td><td>${c.needs_support}</td><td>${c.alerts ? chip(c.alerts, "warn") : 0}</td><td>${c.provisional}</td><td class="small">${c.weak_topics[0] ? esc(c.weak_topics[0][0]) + " · " + c.weak_topics[0][1] + "%" : "–"}</td></tr>`).join("")}</table></div>
  <div class="card" style="margin-top:16px"><h2>Teacher activity</h2><table><tr><th>Teacher</th><th>Official tests</th><th>Materials</th></tr>${d.teachers.map(x => `<tr><td>${esc(x.name)}</td><td>${x.tests_created}</td><td>${x.materials}</td></tr>`).join("")}</table></div>`);
}

// ---------------------------------------------------------------- router
async function route() {
  if (!S.user) return;
  $("#view").onclick = null; $("#view").oninput = null;
  const h = location.hash || home(S.user.role), p = h.replace(/^#\//, "").split("/"); shell(); closeDrawer();
  try {
    if (p[0] === "profile") return await vProfile(p[1]);
    if (S.user.role === "student") {
      if (p[0] === "subject") return await vSubject(+p[1]); if (p[0] === "tutor") return await vTutor(p[1] && +p[1]); if (p[0] === "progress") return await vProgress(p[1] && +p[1]);
      if (p[0] === "test") return await vTest(+p[1]); if (p[0] === "result") return vResult(); return await vStudentHome();
    }
    if (S.user.role === "teacher") { if (p[1] === "class") return await vClass(+p[2], p[3]); if (p[1] === "alerts") return await vAlerts(); if (p[1] === "review") return await vReview(); return await vTeacherHome(); }
    if (S.user.role === "parent") return await vParent();
    if (S.user.role === "admin") return await vAdmin();
  } catch (e) { view(`<div class="card empty">Something went wrong: ${esc(e.message)}<br><br><a class="btn ghost" href="${home(S.user.role)}">Go home</a></div>`); }
}
async function boot(keep) {
  if (!keep) { const m = await api("/meta"); S.users = m.users; S.llm = m.llm_mode; }
  S.user = S.users.find(u => u.id === S.uid) || S.users.find(u => u.role === "student"); S.uid = S.user.id;
  if (!location.hash) location.hash = home(S.user.role);
  route();
}
window.addEventListener("hashchange", route);
boot();
