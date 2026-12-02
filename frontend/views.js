/* Statistics-driven views: student home + progress report, teacher overview + Insights tab.
   Depends on helpers from app.js (api, view, loading, esc, chip, pct, t, S...) and charts.js. Loaded before app.js; used at call time. */

const kpiCard = (label, value, deltaHtml, caption) =>
  `<div class="card kpi"><div class="label">${label}</div><div class="row"><div class="stat">${value}</div>${deltaHtml}</div><div class="cap">${caption}</div></div>`;
const diff = (a, b) => (a == null || b == null) ? null : a - b;
const legend = items => `<div class="legend">${items.map(([cls, txt, col]) => `<span><i class="${cls || ""}" ${col ? `style="background:${col}"` : ""}></i>${txt}</span>`).join("")}</div>`;

// ---------------------------------------------------------------- STUDENT HOME
async function vStudentHome() {
  loading(); const d = await api("/student/dashboard");
  const todo = d.timeline.filter(x => x.status === "available" || x.status === "upcoming").slice(0, 5);
  const recent = d.timeline.filter(x => x.status !== "available" && x.status !== "upcoming").slice(0, 4);
  const open = d.timeline.filter(x => x.kind === "test" && x.status === "available").length;
  const scores = d.subjects.map(s => s.overall).filter(v => v != null), avg = scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : null;
  const sd = d.subjects.map(s => s.score_delta).filter(v => v != null), avgDelta = sd.length ? sd.reduce((a, b) => a + b, 0) / sd.length : null;
  const row = x => `<div class="tl"><span class="dot ${x.status === "available" ? "blue" : x.status === "overdue" ? "bad" : "dark"}"></span><div style="flex:1"><div><b>${esc(x.title)}</b> <span class="mute small">· ${esc(x.subject)}</span></div><div class="xs mute">${x.kind} · due ${fmt(x.due)}</div></div>
    ${x.kind === "test" && x.status === "available" ? `<a class="btn blue sm" href="#/test/${x.id}">${t("start")}</a>` : chip(x.status, x.status === "overdue" ? "bad" : x.status === "available" ? "blue" : "")}</div>`;
  view(`<div class="hero"><div style="max-width:430px"><div class="mute small">Welcome back</div><h1 style="font-size:32px">${esc(d.student.split(" ")[0])} 👋</h1><div class="mute">${open ? `You have <b style="color:#fff">${open} open test${open > 1 ? "s" : ""}</b>. ` : ""}Ask your tutor, practise weak topics and watch your rank move.</div>
      <div class="row" style="margin-top:16px"><a class="btn blue" href="#/tutor">${t("tutor")} →</a><a class="btn" style="background:rgba(255,255,255,.12);border-color:transparent" href="#/progress">My progress</a></div></div>
    <div class="hero-stats"><div class="hs"><div class="k">Average score</div><div class="v"><span data-count="${avg ?? ""}">${num(avg, 1)}</span><small>%</small></div><div style="margin-top:8px">${delta(avgDelta, { unit: " pts" })} <span class="xs mute">vs last week</span></div></div>
    <div class="vr"></div><div class="hs"><div class="k">Open tests</div><div class="v">${open}</div></div></div></div>
  <div class="grid g2" style="margin-top:20px">${d.subjects.map(s => `<div class="card"><div class="row" style="gap:20px">${ring(s.overall, { size: 104, stroke: 10 })}
      <div style="flex:1;min-width:0"><div class="label">${esc(s.class_name)} · ${esc(s.teacher)}</div><h2 style="margin:0 0 8px;font-size:19px">${esc(s.subject)}</h2>
      <div class="row wrap" style="gap:8px"><b style="font-size:20px;letter-spacing:-.03em">${ordinal(s.rank)}</b><span class="mute small">of ${s.class_size}</span>${delta(s.rank_delta, { digits: 0, unit: s.rank_delta ? " place" + (Math.abs(s.rank_delta) > 1 ? "s" : "") : "" })}</div>
      <div class="row wrap" style="margin-top:8px;gap:6px">${s.provisional ? chip(t("provisional") + " · " + s.completeness + "%", "warn") : chip("Verified", "blue")}${delta(s.score_delta, { unit: " pts" })}</div></div></div>
      <div class="row" style="margin-top:16px"><a class="btn blue sm" href="#/progress/${s.id}">Progress report</a><a class="btn ghost sm" href="#/subject/${s.id}">Lessons & tests</a></div></div>`).join("")}</div>
  <div class="grid g21" style="margin-top:20px"><div class="card"><h2>${t("today")}</h2>${todo.length ? todo.map(row).join("") : `<div class="empty">You're all caught up.</div>`}${recent.length ? `<div class="label" style="margin-top:18px">Recent</div>${recent.map(row).join("")}` : ""}</div>
    <div class="card"><h2>${t("recs")}</h2>${d.recommendations.length ? d.recommendations.map(r => `<div class="list"><div><div class="small"><b>${esc(r.topic)}</b> <span class="mute">· ${esc(r.subject)}</span></div><div class="tm" style="margin:8px 0 10px"><i class="weak" style="width:${r.mastery}%"></i></div>
      <div class="row"><button class="btn blue sm" data-prac="${r.cs_id}">Practice</button><a class="btn ghost sm" href="#/tutor/${r.cs_id}">Ask tutor</a></div></div></div>`).join("") : `<div class="empty">No weak topics detected.</div>`}</div></div>`);
  document.querySelectorAll("[data-prac]").forEach(b => b.onclick = () => practice(+b.dataset.prac));
  animateCharts();
}

// ---------------------------------------------------------------- STUDENT PROGRESS REPORT
async function vProgress(cs) {
  loading(); const dash = await api("/student/dashboard"); cs = cs || dash.subjects[0].id;
  const s = await api("/student/stats/" + cs), subj = dash.subjects.find(x => x.id === cs) || dash.subjects[0];
  const tw = s.weekly.this, lw = s.weekly.last, ahead = s.class_size > 1 ? Math.round((s.class_size - s.rank) / (s.class_size - 1) * 100) : null;
  const tests = s.timeline.map(x => ({ label: x.title.replace(/^\S+\s/, ""), this: x.score, last: x.class_avg }));
  const growth = s.growth_pct;
  view(`<div class="pills">${dash.subjects.map(x => `<a href="#/progress/${x.id}" class="${x.id === cs ? "on" : ""}">${esc(x.subject)}</a>`).join("")}</div>
  <div class="hero"><div style="max-width:340px"><div class="mute small">${esc(subj.class_name)} · ${esc(subj.teacher)}</div><h1>${esc(subj.subject)} progress</h1>
      <div class="row wrap" style="margin-top:10px">${s.provisional ? chip(t("provisional") + " · " + s.completeness + "% evidence", "warn") : chip("Verified ranking", "blue")}${growth != null ? `<span class="chip" style="background:rgba(255,255,255,.12);color:#fff">${growth > 0 ? "+" : ""}${growth}% growth</span>` : ""}</div>
      ${s.provisional ? `<p class="small mute" style="margin-top:10px">Some components have no evidence yet, so the score is re-balanced and marked provisional.</p>` : ""}</div>
    <div class="hero-stats">${ring(s.overall, { size: 128, stroke: 12, color: "#60A5FA", small: "overall" })}
      <div class="hs"><div class="k">Your rank</div><div class="v">#${s.rank}<small> / ${s.class_size}</small></div><div style="margin-top:8px">${delta(s.rank_delta, { digits: 0, unit: Math.abs(s.rank_delta) === 1 ? " place" : " places" })} <span class="xs mute">vs last week</span></div></div>
      <div class="vr"></div>
      <div class="hs"><div class="k">Score change</div><div class="v">${s.score_delta == null ? "–" : (s.score_delta > 0 ? "+" : "") + num(s.score_delta, 1)}</div><div class="xs mute" style="margin-top:8px">${s.prev_overall != null ? `was ${num(s.prev_overall, 1)}% last week` : "no result last week"}</div></div>
      <div class="hs"><div class="k">Class position</div><div class="v">${ahead == null ? "–" : ahead}<small>%</small></div><div class="xs mute" style="margin-top:8px">of classmates behind you</div></div></div></div>

  <div class="grid g4" style="margin-top:20px">
    ${kpiCard("AI tutor questions", tw.questions, delta(diff(tw.questions, lw.questions), { digits: 0 }), `Last week <b>${lw.questions}</b>`)}
    ${kpiCard("Quizzes taken", tw.quizzes, delta(diff(tw.quizzes, lw.quizzes), { digits: 0 }), `Last week <b>${lw.quizzes}</b>`)}
    ${kpiCard("Avg quiz score", tw.avg_score == null ? "–" : num(tw.avg_score, 0) + "%", delta(diff(tw.avg_score, lw.avg_score), { digits: 0, unit: " pts" }), `Last week <b>${lw.avg_score == null ? "–" : num(lw.avg_score, 0) + "%"}</b>`)}
    ${kpiCard("Active days", tw.active_days + "<span class='mute' style='font-size:16px'> / 7</span>", delta(diff(tw.active_days, lw.active_days), { digits: 0 }), `Last week <b>${lw.active_days} / 7</b>`)}</div>

  <div class="grid g2" style="margin-top:20px">
    <div class="card"><div class="row sb wrap"><h2>Daily activity</h2>${legend([["", "This week", C.blue], ["", "Last week", C.last]])}</div>${groupedBars(s.daily, { h: 220 })}
      <p class="xs mute" style="margin:8px 0 0">Counts tutor questions, understanding checks, quizzes and homework submitted each day.</p></div>
    <div class="card"><div class="row sb wrap"><h2>Test results vs class average</h2>${legend([["", "You", C.blue], ["", "Class average", C.last]])}</div>${tests.length ? groupedBars(tests, { h: 220, max: 100, fmt: v => Math.round(v) }) : `<div class="empty small">No test results yet</div>`}
      <p class="xs mute" style="margin:8px 0 0">${s.show_class ? "Class average is an anonymous aggregate." : "Class averages appear once at least 5 classmates have results."}</p></div></div>

  <div class="grid g2" style="margin-top:18px">
    <div class="card"><div class="row sb wrap"><h2>Rank over time</h2>${delta(s.rank_delta, { digits: 0, unit: " vs last week" })}</div>
      ${lineChart(s.snapshots.map(x => x.label), [{ name: "Rank", color: C.blue, values: s.snapshots.map(x => x.rank), area: false }], { invert: true, ints: true, fmt: v => "#" + v, h: 190 })}
      <p class="xs mute" style="margin:6px 0 0">Recomputed from the evidence available each week. Higher on the chart = better rank.</p></div>
    <div class="card"><div class="row sb wrap"><h2>Score over time</h2>${delta(s.score_delta, { unit: " pts vs last week" })}</div>
      ${lineChart(s.snapshots.map(x => x.label), [{ name: "Score", color: C.ink, values: s.snapshots.map(x => x.overall), area: true }], { min: 0, max: 100, fmt: v => num(v, 0), h: 190 })}
      <p class="xs mute" style="margin:6px 0 0">${s.gap.to_next != null ? `<b>${num(s.gap.to_next, 1)} points</b> to the next rank` : "You lead the class"}${s.gap.lead != null ? ` · you are <b>${num(s.gap.lead, 1)} points</b> ahead of the next student.` : "."}</p></div></div>

  <div class="grid g12" style="margin-top:18px">
    <div class="card"><h2>Topic strengths & weaknesses</h2>${s.topics.length ? s.topics.map(meter).join("") : `<div class="empty small">Take a test or practice quiz to see topics.</div>`}
      ${legend([["", "Mastery now", C.blue], ["", "Last week", C.last], ...(s.show_class ? [["", "◇ Class average", "transparent"]] : [])])}</div>
    <div class="stack"><div class="card"><h2>How your ${esc(subj.subject)} score is built</h2>${contribBar(s.contributions)}
      <div style="margin-top:10px">${s.contributions.map((c, i) => `<div class="comp ${c.key === s.opportunity ? "opp" : ""}"><div><span class="sw ${SEG[i]}"></span><b class="small">${c.label}</b> <span class="xs mute">weight ${c.eff_weight}%${c.score != null ? " · score " + num(c.score, 0) + "%" : ""}</span>${c.score == null ? " " + chip("no evidence yet", "warn") : ""}</div>
        <div class="right"><b class="mono">${c.points == null ? "–" : num(c.points, 1)}</b><span class="xs mute"> / ${c.max_points}</span></div>${c.key === s.opportunity ? `<div class="xs" style="grid-column:1/-1;margin-top:4px"><span class="good">Biggest opportunity (+${c.headroom} pts):</span> ${esc(c.tip)}</div>` : ""}</div>`).join("")}</div></div>
    <div class="card"><h2>Insights for you</h2>${s.insights.map(i => `<div class="insight"><div class="ico ${i.type}">${{ up: "↑", down: "↓", tip: "★", flat: "•" }[i.type]}</div><div class="small">${esc(i.text)}</div></div>`).join("") || `<div class="empty small">Insights appear after your first results.</div>`}
      <div class="row" style="margin-top:12px"><button class="btn blue sm" id="prac">Practice weak topics</button><a class="btn ghost sm" href="#/tutor/${cs}">Ask the tutor</a></div></div></div></div>
  <div class="privacy" style="margin-top:20px"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 018 0v4"/></svg>
    <span>This page shows only <b>your</b> results. You see your own rank and score; other students' names and scores are never shown — class numbers are anonymous averages.</span></div>`);
  $("#prac").onclick = () => practice(cs); animateCharts();
}

// ---------------------------------------------------------------- TEACHER OVERVIEW
async function vTeacherHome() {
  loading(); const d = await api("/teacher/overview");
  view(`<h1>${t("overview")}</h1><p class="sub">Your classes, how they moved since last week, and who needs attention.</p>
  <div class="grid g2">${d.classes.map(c => `<a class="card" href="#/t/class/${c.id}" style="color:inherit;display:block"><div class="row sb"><div><div class="label">${esc(c.class_name)}</div><h2 style="margin:0;font-size:20px">${esc(c.subject)}</h2></div>${sparkline(c.trend, { w: 120, h: 40 })}</div>
   <div class="row" style="align-items:flex-end;gap:12px;margin:16px 0 4px"><div class="stat" style="font-size:38px">${pct(c.average)}</div><div style="padding-bottom:5px">${delta(diff(c.average, c.avg_prev), { unit: " pts" })} <span class="xs mute">vs last week</span></div></div><div class="xs mute">class average</div>
   <div class="row wrap" style="margin-top:14px">${chip(c.students + " students")}${c.alerts ? chip(c.alerts + " alerts", "warn") : ""}${c.flagged ? chip(c.flagged + " answers to review", "bad") : ""}</div>
   ${c.weak_topics.length ? `<div class="small mute" style="margin-top:12px">Weakest: ${c.weak_topics.map(w => `<b style="color:var(--ink)">${esc(w[0])}</b> ${w[1]}%`).join(" · ")}</div>` : ""}</a>`).join("")}</div>
  ${d.notifications.length ? `<div class="card" style="margin-top:18px"><h2>Recent notifications</h2>${d.notifications.map(n => `<div class="small" style="padding:6px 0;border-bottom:1px solid var(--line)">${esc(n.text)}</div>`).join("")}</div>` : ""}`);
  animateCharts();
}

// ---------------------------------------------------------------- TEACHER INSIGHTS TAB (returns HTML)
async function teacherInsights(cs) {
  const s = await api("/teacher/stats/" + cs), tw = s.weekly.this, lw = s.weekly.last;
  const G = { advanced: ["Advanced", C.blue], progressing: ["Progressing", "#9DBCFB"], needs_support: ["Needs support", C.bad] };
  const stackG = g => { const tot = Object.values(g).reduce((a, b) => a + b, 0) || 1; return `<div class="stacked" style="height:22px">${Object.keys(G).map(k => g[k] ? `<i style="width:${g[k] / tot * 100}%;background:${G[k][1]}" title="${G[k][0]}: ${g[k]}"></i>` : "").join("")}</div><div class="xs mute" style="margin-top:6px">${Object.keys(G).map(k => `${G[k][0]} <b>${g[k]}</b>`).join(" · ")}</div>`; };
  const mover = (m, up) => `<div class="tl" data-sid="${m.student_id}" style="cursor:pointer"><div style="flex:1"><b class="small">${esc(m.name)}</b><div class="xs mute">Rank #${m.prev_rank} → #${m.rank} · score ${num(m.score, 0)}%</div></div>${delta(m.score_delta, { unit: " pts" })}</div>`;
  return `<div class="grid g3">
    ${kpiCard("Active students", `${tw.active_students}<span class="mute" style="font-size:16px"> / ${s.size}</span>`, delta(diff(tw.active_students, lw.active_students), { digits: 0 }), `Last week <b>${lw.active_students}</b>`)}
    ${kpiCard("AI tutor questions", tw.questions, delta(diff(tw.questions, lw.questions), { digits: 0 }), `Last week <b>${lw.questions}</b>`)}
    ${kpiCard("Quizzes completed", tw.quizzes, delta(diff(tw.quizzes, lw.quizzes), { digits: 0 }), `Last week <b>${lw.quizzes}</b>`)}
    ${kpiCard("Avg quiz score", tw.avg_score == null ? "–" : num(tw.avg_score, 0) + "%", delta(diff(tw.avg_score, lw.avg_score), { digits: 1, unit: " pts" }), `Last week <b>${lw.avg_score == null ? "–" : num(lw.avg_score, 0) + "%"}</b>`)}
    ${kpiCard("Understanding checks passed", tw.check_pass == null ? "–" : tw.check_pass + "%", delta(diff(tw.check_pass, lw.check_pass), { digits: 0, unit: " pts" }), `Last week <b>${lw.check_pass == null ? "–" : lw.check_pass + "%"}</b>`)}
    ${kpiCard("Homework submitted", tw.assignments, delta(diff(tw.assignments, lw.assignments), { digits: 0 }), `Last week <b>${lw.assignments}</b>`)}</div>
  ${s.quiet.length ? `<div class="card" style="margin-top:18px;border-color:#F3D9A4;background:var(--warn-soft)"><b>${s.quiet.length} student${s.quiet.length > 1 ? "s" : ""} with no activity this week:</b> ${s.quiet.map(q => esc(q.name)).join(", ")}</div>` : ""}
  <div class="grid g2" style="margin-top:18px">
    <div class="card"><div class="row sb wrap"><h2>Class activity by day</h2>${legend([["", "This week", C.blue], ["", "Last week", C.last]])}</div>${groupedBars(s.daily, { h: 220 })}</div>
    <div class="card"><div class="row sb wrap"><h2>Class average over time</h2>${delta(diff(s.avg_trend.at(-1).avg, s.avg_trend.at(-2).avg), { unit: " pts vs last week" })}</div>${lineChart(s.avg_trend.map(x => x.label), [{ name: "Average", color: C.blue, values: s.avg_trend.map(x => x.avg), area: true }], { min: 0, max: 100, h: 220 })}</div></div>
  <div class="grid g2" style="margin-top:18px">
    <div class="card"><h2>Topic mastery: now vs last week</h2>${s.topics.map((x, i) => meter({ topic: x.topic, mastery: x.now, prev: x.prev, delta: x.delta, level: x.now >= 75 ? "strength" : x.now < 50 ? "weak" : "developing" }, i)).join("")}${legend([["", "Class mastery now", C.blue], ["", "Last week", C.last]])}</div>
    <div class="stack"><div class="card"><h2>Student groups</h2><div class="label">Last week</div>${stackG(s.groups.prev)}<div class="label" style="margin-top:16px">Now</div>${stackG(s.groups.now)}</div>
      <div class="card"><div class="row sb"><h2 style="margin:0">Biggest movers</h2><span class="xs mute">click for details</span></div><div class="label" style="margin-top:12px">Rising</div>${s.risers.map(m => mover(m, true)).join("") || `<div class="xs mute">None this week</div>`}
        <div class="label" style="margin-top:14px">Falling</div>${s.fallers.map(m => mover(m, false)).join("") || `<div class="xs mute">None this week</div>`}</div></div></div>`;
}
