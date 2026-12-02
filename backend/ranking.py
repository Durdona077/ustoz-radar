"""Ranking engine - implements the agreed rules from the product spec (see HANDOFF.md section 4).

Overall = 40% tests + 25% understanding + 20% growth + 10% assignments + 5% participation
Understanding = 40% tests + 25% assignments + 25% AI tutor checks + 10% teacher rubric
Missing components -> weights are re-normalised; ranking is 'provisional' until all 5 components have evidence.
"""
import math
from datetime import datetime

DIFF_W = {"easy": 1, "medium": 2, "hard": 3}
WEIGHTS = {"tests": 0.40, "understanding": 0.25, "growth": 0.20, "assignments": 0.10, "participation": 0.05}
UWEIGHTS = {"tests": 0.40, "assignments": 0.25, "tutor": 0.25, "observations": 0.10}
LATE_PENALTY_PER_DAY = 0.10
GROWTH_CAP = 100.0


def _p(s):
    return datetime.fromisoformat(s)


def blend(vals, weights):
    avail = {k: v for k, v in vals.items() if v is not None}
    if not avail:
        return None
    tw = sum(weights[k] for k in avail)
    return sum(v * weights[k] for k, v in avail.items()) / tw


def _cut(col, as_of):
    """Optional time-travel filter: only evidence submitted at/before `as_of` (ISO string)."""
    return (f" AND {col}<=?", (as_of,)) if as_of else ("", ())


def timeline(db, sid, cs, as_of=None):
    """Latest attempt per test (latest attempt counts), ordered by time. Includes baseline + official only."""
    rows = db.execute(
        """SELECT t.id tid, t.kind, t.difficulty, t.title, a.score_pct, a.submitted_at FROM tests t
           JOIN attempts a ON a.test_id=t.id WHERE t.cs_id=? AND a.student_id=? AND t.kind IN ('official','baseline')""" + _cut("a.submitted_at", as_of)[0] + """
           ORDER BY a.submitted_at""", (cs, sid) + _cut("a.submitted_at", as_of)[1]).fetchall()
    latest = {}
    for r in rows:
        latest[r["tid"]] = r
    return sorted(latest.values(), key=lambda r: r["submitted_at"])


def tests_score(tl):
    off = [r for r in tl if r["kind"] == "official"]
    if not off:
        return None
    w = [DIFF_W.get(r["difficulty"], 2) for r in off]
    return sum(r["score_pct"] * wi for r, wi in zip(off, w)) / sum(w)


def growth(tl):
    """Percent change vs previous result in the same subject; previous==0 -> use baseline; capped at +100%.
    Returns (growth_pct, growth_score_0_100). Score maps 0% -> 50 (neutral), +100% -> 100, -100% -> 0 (ASSUMPTION, see handoff)."""
    if len(tl) < 2:
        return None, None
    cur, prev = tl[-1]["score_pct"], tl[-2]["score_pct"]
    if prev == 0:
        base = next((r["score_pct"] for r in tl if r["kind"] == "baseline"), 0)
        prev = base
    if prev == 0:
        return None, None
    g = (cur - prev) / prev * 100
    g = min(g, GROWTH_CAP)
    g = max(g, -100.0)
    return round(g, 1), max(0.0, min(100.0, 50 + g / 2))


def assignments_score(db, sid, cs, as_of=None):
    rows = db.execute(
        """SELECT s.score, s.submitted_at, s.excused, a.max_score, a.due, a.title FROM submissions s
           JOIN assignments a ON a.id=s.assignment_id WHERE a.cs_id=? AND s.student_id=?""" + _cut("s.submitted_at", as_of)[0], (cs, sid) + _cut("s.submitted_at", as_of)[1]).fetchall()
    if not rows:
        return None, []
    out, vals = [], []
    for r in rows:
        late_days = 0
        if not r["excused"] and _p(r["submitted_at"]) > _p(r["due"]):
            late_days = math.ceil((_p(r["submitted_at"]) - _p(r["due"])).total_seconds() / 86400)
        eff = r["score"] * max(0.0, 1 - LATE_PENALTY_PER_DAY * late_days)   # 10% of earned score per calendar day, floor 0
        pct = eff / r["max_score"] * 100
        vals.append(pct)
        out.append({"title": r["title"], "raw": r["score"], "late_days": late_days, "final": round(eff, 1)})
    return sum(vals) / len(vals), out


def participation_score(db, sid, cs):
    total = db.execute("SELECT COUNT(*) FROM activities WHERE cs_id=?", (cs,)).fetchone()[0]
    if not total:
        return None
    done = db.execute("""SELECT COUNT(*) FROM activity_completions c JOIN activities a ON a.id=c.activity_id
                         WHERE a.cs_id=? AND c.student_id=?""", (cs, sid)).fetchone()[0]
    return done / total * 100 if done else None


def tutor_score(db, sid, cs, as_of=None):
    r = db.execute("SELECT COUNT(*) n, SUM(passed) p FROM tutor_checks WHERE student_id=? AND cs_id=?" + _cut("created", as_of)[0], (sid, cs) + _cut("created", as_of)[1]).fetchone()
    return (r["p"] or 0) / r["n"] * 100 if r["n"] else None


def observation_score(db, sid, cs, as_of=None):
    r = db.execute("SELECT AVG(level) l, COUNT(*) n FROM observations WHERE student_id=? AND cs_id=?" + _cut("created", as_of)[0], (sid, cs) + _cut("created", as_of)[1]).fetchone()
    return r["l"] / 4 * 100 if r["n"] else None      # Beginning=1 ... Advanced=4


def student_subject(db, sid, cs, as_of=None):
    tl = timeline(db, sid, cs, as_of)
    ts = tests_score(tl)
    g_pct, g_score = growth(tl)
    a_score, a_detail = assignments_score(db, sid, cs, as_of)
    p_score = participation_score(db, sid, cs)
    tu, ob = tutor_score(db, sid, cs, as_of), observation_score(db, sid, cs, as_of)
    und = blend({"tests": ts, "assignments": a_score, "tutor": tu, "observations": ob}, UWEIGHTS)
    comps = {"tests": ts, "understanding": und, "growth": g_score, "assignments": a_score, "participation": p_score}
    overall = blend(comps, WEIGHTS)
    missing = [k for k, v in comps.items() if v is None]
    r1 = lambda x: None if x is None else round(x, 1)
    return {
        "student_id": sid, "cs_id": cs,
        "components": {k: r1(v) for k, v in comps.items()},
        "understanding_sources": {"tests": r1(ts), "assignments": r1(a_score), "tutor": r1(tu), "observations": r1(ob)},
        "growth_pct": g_pct, "assignment_detail": a_detail,
        "overall": r1(overall), "provisional": bool(missing), "missing": missing,
        "completeness": round((5 - len(missing)) / 5 * 100),
        "history": [{"title": r["title"], "kind": r["kind"], "difficulty": r["difficulty"], "score": r["score_pct"], "at": r["submitted_at"]} for r in tl],
    }


def class_ranking(db, cs, as_of=None):
    cls = db.execute("SELECT class_id FROM class_subjects WHERE id=?", (cs,)).fetchone()["class_id"]
    studs = db.execute("SELECT u.id, u.name FROM users u JOIN enrollments e ON e.student_id=u.id WHERE e.class_id=?", (cls,)).fetchall()
    rows = []
    for s in studs:
        d = student_subject(db, s["id"], cs, as_of)
        d["name"] = s["name"]
        rows.append(d)
    rows.sort(key=lambda r: (r["overall"] is None, -(r["overall"] or 0)))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
        o = r["overall"] or 0
        r["group"] = "advanced" if o >= 75 else "progressing" if o >= 55 else "needs_support"
    return rows


def topic_mastery(db, sid, cs, as_of=None):
    """Topic mastery from the latest attempt of every test (official, baseline, practice)."""
    rows = db.execute(
        """SELECT q.topic, aa.correct, q.points, a.test_id, a.submitted_at FROM attempt_answers aa
           JOIN attempts a ON a.id=aa.attempt_id JOIN questions q ON q.id=aa.question_id
           JOIN tests t ON t.id=a.test_id WHERE a.student_id=? AND t.cs_id=?""" + _cut("a.submitted_at", as_of)[0] + """ ORDER BY a.submitted_at""", (sid, cs) + _cut("a.submitted_at", as_of)[1]).fetchall()
    latest_attempt = {}
    for r in rows:
        latest_attempt[r["test_id"]] = r["submitted_at"]
    agg = {}
    for r in rows:
        if r["submitted_at"] != latest_attempt[r["test_id"]]:
            continue
        a = agg.setdefault(r["topic"], [0.0, 0.0, 0])
        a[0] += r["correct"] * r["points"]; a[1] += r["points"]
        if r["correct"] < 0.5:
            a[2] += 1
    return {t: {"mastery": round(v[0] / v[1] * 100) if v[1] else None, "wrong": v[2]} for t, v in agg.items()}


def class_topic_mastery(db, cs, as_of=None):
    cls = db.execute("SELECT class_id FROM class_subjects WHERE id=?", (cs,)).fetchone()["class_id"]
    ids = [r[0] for r in db.execute("SELECT student_id FROM enrollments WHERE class_id=?", (cls,))]
    acc = {}
    for s in ids:
        for t, v in topic_mastery(db, s, cs, as_of).items():
            if v["mastery"] is not None:
                acc.setdefault(t, []).append(v["mastery"])
    return {t: round(sum(v) / len(v)) for t, v in acc.items()}


def parallel_comparison(db, cs):
    subj = db.execute("SELECT subject FROM class_subjects WHERE id=?", (cs,)).fetchone()["subject"]
    out = []
    for r in db.execute("SELECT cs.id, c.name FROM class_subjects cs JOIN classes c ON c.id=cs.class_id WHERE cs.subject=? AND c.grade=(SELECT c2.grade FROM class_subjects x JOIN classes c2 ON c2.id=x.class_id WHERE x.id=?)", (subj, cs)):
        rows = [x["overall"] for x in class_ranking(db, r["id"]) if x["overall"] is not None]
        out.append({"class": r["name"], "cs_id": r["id"], "average": round(sum(rows) / len(rows), 1) if rows else None})
    return out


def alerts_for(db, cs):
    """AI-style intervention alerts: repeated mistakes, declining performance, persistent weak topics -- with evidence."""
    out = []
    cls = db.execute("SELECT class_id FROM class_subjects WHERE id=?", (cs,)).fetchone()["class_id"]
    studs = db.execute("SELECT u.id, u.name FROM users u JOIN enrollments e ON e.student_id=u.id WHERE e.class_id=?", (cls,)).fetchall()
    for s in studs:
        d = student_subject(db, s["id"], cs)
        mastery = topic_mastery(db, s["id"], cs)
        weak = [(t, v) for t, v in mastery.items() if v["mastery"] is not None and v["mastery"] < 40 and v["wrong"] >= 2]
        for topic, v in sorted(weak, key=lambda x: x[1]["mastery"])[:1]:       # one alert per student: the worst topic
            fails = db.execute("SELECT COUNT(*) FROM tutor_checks WHERE student_id=? AND cs_id=? AND topic=? AND passed=0", (s["id"], cs, topic)).fetchone()[0]
            status = "confirmed" if fails >= 1 else "possible"
            ev = [f"{v['wrong']} wrong answers in '{topic}' (mastery {v['mastery']}%)"]
            if fails:
                ev.append(f"{fails} failed AI tutor understanding check(s) on the same topic")
            out.append({"student_id": s["id"], "student": s["name"], "cs_id": cs, "type": "misconception", "status": status,
                        "topic": topic, "summary": f"{status.capitalize()} misconception: {topic}", "evidence": ev,
                        "action": f"Assign targeted practice on '{topic}' and review the lesson."})
        if d["growth_pct"] is not None and d["growth_pct"] < -10:
            out.append({"student_id": s["id"], "student": s["name"], "cs_id": cs, "type": "decline", "status": "confirmed", "topic": None,
                        "summary": "Declining performance", "evidence": [f"Latest result is {abs(d['growth_pct'])}% lower than the previous one"],
                        "action": "Talk to the student; assign a recovery plan with lessons and practice."})
    return out


def misconceptions(db, cs):
    """Class-level misconception analytics ("14 of 30 students confuse X and Y").
    Rule from the spec: a single wrong answer never confirms a misconception.
      possible  = wrong option tagged with a misconception label picked once
      confirmed = same label hit >= 2 times, OR a failed AI-tutor understanding check on the same topic
    Uses the latest attempt per official/baseline test."""
    import json as _json
    from bank import MISC_HINT
    cls = db.execute("SELECT class_id FROM class_subjects WHERE id=?", (cs,)).fetchone()["class_id"]
    studs = db.execute("SELECT u.id, u.name FROM users u JOIN enrollments e ON e.student_id=u.id WHERE e.class_id=?", (cls,)).fetchall()
    out = {}
    for s in studs:
        rows = db.execute(
            """SELECT q.topic, q.misconceptions, aa.answer, a.test_id, a.id attempt_id FROM attempt_answers aa
               JOIN attempts a ON a.id=aa.attempt_id JOIN questions q ON q.id=aa.question_id JOIN tests t ON t.id=a.test_id
               WHERE a.student_id=? AND t.cs_id=? AND t.kind IN ('official','baseline') AND q.misconceptions IS NOT NULL
               ORDER BY a.id""", (s["id"], cs)).fetchall()
        latest = {}
        for r in rows:
            latest[r["test_id"]] = r["attempt_id"]
        hits = {}
        for r in rows:
            if r["attempt_id"] != latest[r["test_id"]]:
                continue
            label = _json.loads(r["misconceptions"]).get(r["answer"])
            if label:
                h = hits.setdefault(label, {"n": 0, "topic": r["topic"]})
                h["n"] += 1
        for label, h in hits.items():
            fails = db.execute("SELECT COUNT(*) FROM tutor_checks WHERE student_id=? AND cs_id=? AND topic=? AND passed=0", (s["id"], cs, h["topic"])).fetchone()[0]
            status = "confirmed" if (h["n"] >= 2 or fails >= 1) else "possible"
            o = out.setdefault(label, {"label": label, "topic": h["topic"], "students": [], "hint": MISC_HINT.get(label)})
            o["students"].append({"student_id": s["id"], "name": s["name"], "status": status, "evidence": h["n"], "failed_checks": fails})
    res = []
    for o in out.values():
        o["affected"] = len(o["students"])
        o["confirmed"] = sum(1 for x in o["students"] if x["status"] == "confirmed")
        o["class_size"] = len(studs)
        res.append(o)
    res.sort(key=lambda o: (-o["confirmed"], -o["affected"]))
    return res
