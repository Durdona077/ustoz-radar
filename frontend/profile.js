/* Profile area: avatar, overview, to-do list, library. Loaded before app.js; uses its globals (S, api, view, esc, chip, toast, openDrawer, closeDrawer). */
const av = (id, size = 40, cls = "") => `<img class="av ${cls}" width="${size}" height="${size}" style="width:${size}px;height:${size}px" src="/api/avatar/${id}?v=${S.avv || 0}" alt="" loading="lazy">`;
const ROLE_LABEL = { student: "Student", teacher: "Teacher", parent: "Parent", admin: "School admin" };
const P = { tab: "overview", todoFilter: "open", libFilter: "all", libQ: "", data: null, todos: null, lib: null };
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const dayLabel = d => {
  if (!d) return ""; const s = d.slice(0, 10), t0 = today(), tm = new Date(Date.now() + 864e5), t1 = `${tm.getFullYear()}-${String(tm.getMonth() + 1).padStart(2, "0")}-${String(tm.getDate()).padStart(2, "0")}`;
  return s === t0 ? "Today" : s === t1 ? "Tomorrow" : new Date(s + "T12:00:00").toLocaleDateString([], { month: "short", day: "numeric" });
};
const BADGE_ICON = { first: "M5 12l5 5 9-10", perfect: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z", top3: "M7 4h10v5a5 5 0 01-10 0zM5 5H3v2a3 3 0 003 3M19 5h2v2a3 3 0 01-3 3M12 14v4M8 20h8", curious: "M12 3a6 6 0 00-3 11.2V17h6v-2.8A6 6 0 0012 3zM9.5 20h5", active: "M13 2L4 14h7l-1 8 9-12h-7z", climber: "M3 17l6-6 4 4 8-8M15 7h6v6", author: "M4 4h12a3 3 0 013 3v13H7a3 3 0 01-3-3zM4 17a3 3 0 013-3h12", builder: "M9 11l3 3 8-8M4 5h10M4 12h3M4 19h10", inbox: "M3 13l3-8h12l3 8v6H3zM3 13h5l1 3h6l1-3h5", mentor: "M2 9l10-5 10 5-10 5zM6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5", multi: "M3 5h8v8H3zM13 11h8v8h-8z" };
const badgeIco = id => `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${BADGE_ICON[id] || BADGE_ICON.first}"/></svg>`;

function profileHero(d) {
  const u = d.user, p = d.profile, subj = (d.subjects || d.classes || []).map(x => `${x.subject}${x.class_name ? " · " + x.class_name : ""}`);
  const uniq = [...new Set(subj)];
  return `<div class="hero profile-hero"><div class="row" style="gap:22px;align-items:center;flex-wrap:wrap">
    <div class="av-wrap">${av(u.id, 112, "av-xl")}<label class="av-edit" title="Change photo"><input type="file" id="avfile" accept="image/png,image/jpeg,image/webp" hidden>
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3v11H4zM12 17a4 4 0 100-8 4 4 0 000 8z"/></svg></label></div>
    <div style="min-width:220px;max-width:520px"><div class="row" style="gap:8px;flex-wrap:wrap"><span class="chip dark" style="background:rgba(255,255,255,.14);color:#fff">${ROLE_LABEL[u.role]}</span>${uniq.slice(0, 4).map(x => `<span class="chip" style="background:rgba(255,255,255,.08);color:#D6DCE8">${esc(x)}</span>`).join("")}</div>
      <h1 style="color:#fff;margin:8px 0 4px">${esc(u.name)}</h1>
      <div style="color:#C9D1E0;font-size:14px;line-height:1.5">${esc(p.bio) || '<span style="opacity:.7">Add a short bio so people know who you are.</span>'}</div>
      <div class="row" style="gap:16px;margin-top:10px;color:#AEB6C4;font-size:13px;flex-wrap:wrap">${p.email ? `<span>✉ ${esc(p.email)}</span>` : ""}${p.phone ? `<span>☎ ${esc(p.phone)}</span>` : ""}</div></div></div>
    <div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn blue" data-act="edit">Edit profile</button>${p.custom_avatar ? `<button class="btn" style="background:rgba(255,255,255,.12);border-color:transparent" data-act="resetav">Use illustration</button>` : ""}</div></div>`;
}
const statRow = d => d.stats && d.stats.length ? `<div class="grid g4" style="margin:18px 0">${d.stats.map(([k, v]) => `<div class="card"><div class="label">${esc(k)}</div><div class="stat">${v ?? "–"}${k.includes("score") && v != null ? "%" : ""}</div></div>`).join("")}</div>` : "";
const badgeGrid = bs => `<div class="badges">${bs.map(b => `<div class="badge ${b.earned ? "on" : ""}" title="${esc(b.desc)}"><div class="bi">${badgeIco(b.id)}</div><b>${esc(b.title)}</b><span>${esc(b.desc)}</span>${b.earned ? "" : '<em>Locked</em>'}</div>`).join("")}</div>`;

function todoRow(x) {
  const over = !x.done && x.due && x.due.slice(0, 10) < today();
  return `<div class="todo ${x.done ? "done" : ""}"><label class="ck"><input type="checkbox" data-act="toggle" data-id="${x.id}" ${x.done ? "checked" : ""}><i></i></label>
    <div style="flex:1;min-width:0"><div class="tt">${esc(x.title)}</div><div class="row" style="gap:6px;margin-top:3px">${x.priority === "high" ? chip("High", "bad") : x.priority === "low" ? chip("Low") : ""}${x.due ? chip((over ? "Overdue · " : "") + dayLabel(x.due), over ? "bad" : "") : ""}</div></div>
    <button class="icon-btn" data-act="deltodo" data-id="${x.id}" title="Delete" aria-label="Delete task">×</button></div>`;
}
const schoolRow = x => `<a class="todo school" href="${x.link}"><span class="ico ${x.kind === "alert" ? "down" : "up"}" style="flex:none">${x.kind === "test" ? "✎" : x.kind === "assignment" ? "▤" : x.kind === "alert" ? "!" : "✓"}</span>
  <div style="flex:1;min-width:0"><div class="tt">${esc(x.title)}</div><div class="xs mute">${x.due ? "Due " + fmt(x.due) : "From school"}</div></div><span class="xs good">Open →</span></a>`;

async function vProfile(tab) {
  P.tab = ["todo", "library"].includes(tab) ? tab : "overview";
  if (S.user.role === "parent" || S.user.role === "admin") { if (P.tab === "library") P.tab = "overview"; }
  loading();
  const [d, td] = await Promise.all([api("/profile"), api("/todos")]); P.data = d; P.todos = td;
  if (P.tab === "library") P.lib = await api("/library");
  const lib = S.user.role === "student" || S.user.role === "teacher";
  const open = td.mine.filter(x => !x.done).length;
  view(`${profileHero(d)}${statRow(d)}
    <div class="tabs"><a href="#/profile" class="${P.tab === "overview" ? "on" : ""}">Overview</a><a href="#/profile/todo" class="${P.tab === "todo" ? "on" : ""}">To-do${open ? ` (${open})` : ""}</a>${lib ? `<a href="#/profile/library" class="${P.tab === "library" ? "on" : ""}">Library</a>` : ""}</div>
    <div id="ptab">${P.tab === "todo" ? todoTab() : P.tab === "library" ? libTab() : overviewTab()}</div>`);
  bindProfile();
}

function overviewTab() {
  const d = P.data, p = d.profile, u = d.user, td = P.todos;
  const mine = td.mine.filter(x => !x.done).slice(0, 4), school = td.school.slice(0, 3);
  const todoCard = `<div class="card"><div class="row sb"><h2 style="margin:0">To-do</h2><a class="small" href="#/profile/todo">View all →</a></div><div style="margin-top:12px">${school.map(schoolRow).join("")}${mine.map(todoRow).join("") || (school.length ? "" : '<div class="empty small">Nothing to do. Add a task in the To-do tab.</div>')}</div></div>`;
  let left = "";
  if (u.role === "student") {
    left = `<div class="card"><h2>My subjects</h2><div class="list">${d.subjects.map(s => `<a class="row sb subj-row" href="#/progress/${s.cs_id}"><div class="row" style="gap:12px">${av(s.teacher_id, 38)}<div><b>${esc(s.subject)}</b><div class="xs mute">${esc(s.teacher)} · ${esc(s.class_name)}</div></div></div>
      <div class="row" style="gap:10px"><b class="mono">${s.overall != null ? Math.round(s.overall) + "%" : "–"}</b>${chip("#" + (s.rank ?? "–") + " of " + s.class_size, "blue")}${s.moved ? delta(s.moved, { digits: 0 }) : ""}</div></a>`).join("")}</div></div>`;
  } else if (u.role === "teacher") {
    left = `<div class="card"><h2>My classes</h2><table><tr><th>Class</th><th>Subject</th><th>Students</th><th>Average</th></tr>${d.classes.map(c => `<tr class="click" onclick="location.hash='#/t/class/${c.cs_id}'"><td><b>${esc(c.class_name)}</b></td><td>${esc(c.subject)}</td><td>${c.students}</td><td class="mono"><b>${c.avg != null ? c.avg + "%" : "–"}</b></td></tr>`).join("")}</table></div>`;
  } else if (u.role === "parent") {
    left = `<div class="card"><h2>My children</h2><div class="list">${(d.children || []).map(c => `<a class="row" style="gap:12px" href="#/p">${av(c.id, 38)}<b>${esc(c.name)}</b></a>`).join("") || '<div class="empty small">No linked children</div>'}</div></div>`;
  } else left = `<div class="card"><h2>School administration</h2><p class="mute">Use the School tab to see classes, teachers and analytics.</p></div>`;
  const about = `<div class="card"><h2>${u.role === "student" ? "My goal" : u.role === "teacher" ? "Teaching goal" : "About"}</h2>${p.goal ? `<div style="font-size:17px;font-weight:640;line-height:1.4">${esc(p.goal)}</div>` : '<div class="mute small">No goal yet. Edit your profile to set one.</div>'}
    ${p.interests ? `<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:14px">${p.interests.split(",").map(x => x.trim()).filter(Boolean).map(x => chip(x, "blue")).join("")}</div>` : ""}</div>`;
  const badges = d.badges.length ? `<div class="card" style="margin-top:18px"><div class="row sb"><h2 style="margin:0">Achievements</h2><span class="small mute">${d.badges.filter(b => b.earned).length} / ${d.badges.length} earned</span></div><div style="margin-top:14px">${badgeGrid(d.badges)}</div></div>` : "";
  return `<div class="grid g21">${left}${about}</div><div class="grid g2" style="margin-top:18px">${todoCard}${S.user.role === "student" || S.user.role === "teacher" ? libPreview() : ""}</div>${badges}`;
}
function libPreview() {
  return `<div class="card"><div class="row sb"><h2 style="margin:0">Library</h2><a class="small" href="#/profile/library">Open library →</a></div><div class="empty small" id="libprev" style="margin-top:12px">Loading…</div></div>`;
}

function todoTab() {
  const f = P.todoFilter, all = P.todos.mine, open = all.filter(x => !x.done), done = all.filter(x => x.done), shown = f === "open" ? open : done;
  const pct0 = all.length ? Math.round(100 * done.length / all.length) : 0;
  return `<div class="grid g21"><div>
    <div class="card"><form id="todoform" class="row" style="gap:8px;flex-wrap:wrap"><input type="text" id="tt" placeholder="Add a task…" maxlength="160" style="flex:1;min-width:200px" aria-label="Task title">
      <input type="date" id="td" aria-label="Due date"><select id="tp" aria-label="Priority"><option value="normal">Normal</option><option value="high">High</option><option value="low">Low</option></select><button class="btn blue" type="submit">Add</button></form></div>
    <div class="pills" style="margin:16px 0 12px"><a href="#" data-act="tf" data-v="open" class="${f === "open" ? "on" : ""}">Open (${open.length})</a><a href="#" data-act="tf" data-v="done" class="${f === "done" ? "on" : ""}">Done (${done.length})</a></div>
    <div class="card" style="padding:8px 18px">${shown.map(todoRow).join("") || `<div class="empty small" style="padding:22px">${f === "open" ? "All clear. Nice work!" : "No completed tasks yet."}</div>`}</div></div>
    <div><div class="card"><h2>Progress</h2><div class="row" style="gap:14px;align-items:center">${ring(pct0, { size: 92, stroke: 10, small: "% done" })}<div class="small mute">${done.length} of ${all.length} tasks done</div></div></div>
    <div class="card" style="margin-top:18px"><h2>From school</h2>${P.todos.school.map(schoolRow).join("") || '<div class="empty small">Nothing due from school.</div>'}</div></div></div>`;
}

function libTab() {
  const items = (P.lib || []).filter(x => (P.libFilter === "all" || x.kind === P.libFilter) && (!P.libQ || (x.title + " " + (x.tag || "") + " " + (x.content || "")).toLowerCase().includes(P.libQ.toLowerCase())));
  const KL = { material: "Material", note: "Note", link: "Link" };
  const card = x => `<div class="card lib-item" data-act="openlib" data-id="${x.id}" tabindex="0"><div class="row sb"><span class="chip ${x.kind === "material" ? "blue" : x.kind === "note" ? "dark" : ""}">${KL[x.kind]}</span>${x.tag || x.subject ? `<span class="xs mute">${esc(x.tag || x.subject)}</span>` : ""}</div>
    <b style="display:block;margin:10px 0 4px;font-size:16px">${esc(x.title)}</b><div class="small mute lib-prev">${x.missing ? "No longer available" : esc((x.kind === "link" ? x.url : x.content) || "").slice(0, 120)}</div>
    <div class="row sb" style="margin-top:12px"><span class="xs mute">${x.kind === "material" && x.version ? "v" + x.version + " · " : ""}${fmt(x.updated)}</span><button class="icon-btn" data-act="dellib" data-id="${x.id}" title="Remove" aria-label="Remove from library">×</button></div></div>`;
  return `<div class="row sb wrap" style="margin-bottom:16px;gap:10px"><div class="pills" style="margin:0">${["all", "material", "note", "link"].map(k => `<a href="#" data-act="lf" data-v="${k}" class="${P.libFilter === k ? "on" : ""}">${k === "all" ? "All" : KL[k] + "s"}</a>`).join("")}</div>
    <div class="row" style="gap:8px"><input type="text" id="libq" placeholder="Search library…" value="${esc(P.libQ)}" style="width:200px" aria-label="Search library"><button class="btn blue" data-act="addmat">Save material</button><button class="btn ghost" data-act="addnote">New note</button><button class="btn ghost" data-act="addlink">Add link</button></div></div>
    <div class="grid g3" id="libgrid">${items.map(card).join("") || `<div class="card empty" style="grid-column:1/-1">${P.lib && P.lib.length ? "Nothing matches your filter." : "Your library is empty. Save a lesson, jot a note or add a useful link."}</div>`}</div>`;
}

async function reloadProfile(tab) { if (location.hash.replace("#/profile", "").replace("/", "") === (tab || "") || true) await vProfile(tab ?? (P.tab === "overview" ? "" : P.tab)); }

function bindProfile() {
  const v = $("#view");
  if (P.tab === "overview" && $("#libprev")) api("/library").then(l => { const el = $("#libprev"); if (!el) return; el.className = ""; el.innerHTML = l.length ? l.slice(0, 4).map(x => `<div class="row" style="gap:10px;padding:8px 0;border-bottom:1px solid var(--line)"><span class="chip ${x.kind === "material" ? "blue" : ""}">${x.kind}</span><b class="small" style="flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(x.title)}</b></div>`).join("") : '<div class="empty small">Nothing saved yet.</div>'; }).catch(() => { });
  animateCharts(v);
  v.onchange = async e => {
    if (e.target.id === "avfile") return uploadAvatar(e.target.files[0]);
    if (e.target.dataset.act === "toggle") { await api(`/todos/${e.target.dataset.id}`, "PATCH", { done: e.target.checked }); P.todos = await api("/todos"); refreshTab(); }
  };
  v.oninput = e => { if (e.target.id === "libq") { P.libQ = e.target.value; const g = $("#ptab"); const pos = e.target.selectionStart; g.innerHTML = libTab(); const q = $("#libq"); q.focus(); q.setSelectionRange(pos, pos); } };
  v.onsubmit = async e => {
    e.preventDefault(); if (e.target.id !== "todoform") return;
    const title = $("#tt").value.trim(); if (!title) return; const due = $("#td").value;
    try { await api("/todos", "POST", { title, due: due ? due + "T23:59:00" : null, priority: $("#tp").value }); P.todos = await api("/todos"); refreshTab(); $("#tt")?.focus(); } catch (err) { toast(err.message); }
  };
  v.onkeydown = e => { if (e.key === "Enter" && e.target.classList?.contains("lib-item")) e.target.click(); };
  v.onclick = async e => {
    const a = e.target.closest("[data-act]"); if (!a) return; const act = a.dataset.act, id = +a.dataset.id;
    if (act === "toggle") return;
    e.preventDefault?.();
    try {
      if (act === "edit") return editDrawer();
      if (act === "resetav") { await api("/profile/avatar", "DELETE"); S.avv = Date.now(); toast("Using the illustrated portrait"); return vProfile(P.tab === "overview" ? "" : P.tab); }
      if (act === "deltodo") { await api(`/todos/${id}`, "DELETE"); P.todos = await api("/todos"); return refreshTab(); }
      if (act === "tf") { P.todoFilter = a.dataset.v; return refreshTab(); }
      if (act === "lf") { P.libFilter = a.dataset.v; return refreshTab(); }
      if (act === "dellib") { e.stopPropagation(); await api(`/library/${id}`, "DELETE"); P.lib = await api("/library"); toast("Removed from library"); return refreshTab(); }
      if (act === "openlib") return openLib(id);
      if (act === "addmat") return addMaterialDrawer();
      if (act === "addnote") return noteDrawer();
      if (act === "addlink") return linkDrawer();
    } catch (err) { toast(err.message); }
  };
}
function refreshTab() { $("#ptab").innerHTML = P.tab === "todo" ? todoTab() : P.tab === "library" ? libTab() : overviewTab(); animateCharts($("#ptab")); const open = P.todos.mine.filter(x => !x.done).length; const tb = document.querySelectorAll(".tabs a")[1]; if (tb) tb.textContent = "To-do" + (open ? ` (${open})` : ""); }

function uploadAvatar(file) {
  if (!file) return;
  const img = new Image(), url = URL.createObjectURL(file);
  img.onload = async () => {
    const s = Math.min(img.width, img.height), c = document.createElement("canvas"); c.width = c.height = 320;
    c.getContext("2d").drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, 320, 320); URL.revokeObjectURL(url);
    try { await api("/profile/avatar", "POST", { data_url: c.toDataURL("image/jpeg", 0.85) }); S.avv = Date.now(); toast("Photo updated"); shell(); vProfile(P.tab === "overview" ? "" : P.tab); } catch (e) { toast(e.message); }
  };
  img.onerror = () => toast("Could not read that image"); img.src = url;
}

function editDrawer() {
  const p = P.data.profile;
  openDrawer(`<h2>Edit profile</h2><form id="pf" class="stack" style="display:grid;gap:12px">
    <label class="small"><b>Bio</b><textarea name="bio" maxlength="400">${esc(p.bio)}</textarea></label>
    <label class="small"><b>${S.user.role === "student" ? "My goal" : "Goal"}</b><input type="text" name="goal" maxlength="160" value="${esc(p.goal)}"></label>
    <label class="small"><b>Interests</b> <span class="mute">(comma separated)</span><input type="text" name="interests" maxlength="160" value="${esc(p.interests)}"></label>
    <label class="small"><b>Email</b><input type="text" name="email" value="${esc(p.email)}"></label>
    <label class="small"><b>Phone</b><input type="text" name="phone" maxlength="30" value="${esc(p.phone)}"></label>
    <div class="row" style="gap:8px"><button class="btn blue" type="submit">Save</button><button class="btn ghost" type="button" id="pcancel">Cancel</button></div></form>`);
  $("#pcancel").onclick = closeDrawer;
  $("#pf").onsubmit = async e => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.target)); try { await api("/profile", "PUT", f); closeDrawer(); toast("Profile saved"); vProfile(P.tab === "overview" ? "" : P.tab); } catch (err) { toast(err.message); } };
}
async function addMaterialDrawer() {
  const av2 = await api("/library/available");
  openDrawer(`<h2>Save a material</h2><p class="small mute">Materials stay linked to your teacher's latest approved version.</p>${av2.length ? `<div class="list">${av2.map(m => `<div class="row sb" style="padding:10px 0"><div><b class="small">${esc(m.title)}</b><div class="xs mute">${esc(m.subject)} · ${esc(m.topic)} · ${esc(m.class_name)}</div></div><button class="btn sm blue" data-save="${m.id}" data-title="${esc(m.title)}" data-tag="${esc(m.subject)}">Save</button></div>`).join("")}</div>` : '<div class="empty">Everything is already saved.</div>'}`);
  $("#drawer").onclick = async e => { const b = e.target.closest("[data-save]"); if (!b) return; try { await api("/library", "POST", { kind: "material", title: b.dataset.title, ref_id: +b.dataset.save, tag: b.dataset.tag }); b.textContent = "Saved ✓"; b.disabled = true; P.lib = await api("/library"); refreshTab(); } catch (err) { toast(err.message); } };
}
function noteDrawer(it) {
  openDrawer(`<h2>${it ? "Edit note" : "New note"}</h2><form id="nf" style="display:grid;gap:12px"><input type="text" name="title" placeholder="Title" maxlength="120" required value="${esc(it?.title)}"><input type="text" name="tag" placeholder="Tag (e.g. Math)" maxlength="30" value="${esc(it?.tag)}"><textarea name="content" style="min-height:240px" placeholder="Write your note…">${esc(it?.content)}</textarea><div class="row" style="gap:8px"><button class="btn blue" type="submit">Save</button><button class="btn ghost" type="button" id="ncancel">Cancel</button></div></form>`);
  $("#ncancel").onclick = closeDrawer;
  $("#nf").onsubmit = async e => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.target)); try { if (it) await api(`/library/${it.id}`, "PUT", { kind: "note", ...f }); else await api("/library", "POST", { kind: "note", ...f }); P.lib = await api("/library"); closeDrawer(); refreshTab(); toast("Note saved"); } catch (err) { toast(err.message); } };
}
function linkDrawer() {
  openDrawer(`<h2>Add a link</h2><form id="lf2" style="display:grid;gap:12px"><input type="text" name="title" placeholder="Title" maxlength="120" required><input type="text" name="url" placeholder="https://…" required><input type="text" name="tag" placeholder="Tag (optional)" maxlength="30"><div class="row" style="gap:8px"><button class="btn blue" type="submit">Add</button><button class="btn ghost" type="button" id="lcancel">Cancel</button></div></form>`);
  $("#lcancel").onclick = closeDrawer;
  $("#lf2").onsubmit = async e => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.target)); try { await api("/library", "POST", { kind: "link", ...f }); P.lib = await api("/library"); closeDrawer(); refreshTab(); toast("Link added"); } catch (err) { toast(err.message); } };
}
function openLib(id) {
  const it = P.lib.find(x => x.id === id); if (!it) return;
  if (it.kind === "note") return noteDrawer(it);
  if (it.kind === "link") return window.open(it.url, "_blank", "noopener");
  openDrawer(`<span class="chip blue">Material</span><h2 style="margin-top:10px">${esc(it.title)}</h2><div class="xs mute" style="margin-bottom:12px">${esc(it.subject || "")} · ${esc(it.topic || "")} · v${it.version || 1}</div>${it.content ? `<div style="white-space:pre-wrap;line-height:1.65">${esc(it.content)}</div>` : '<div class="empty">This material is no longer available.</div>'}`);
}
