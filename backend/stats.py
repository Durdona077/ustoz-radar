"""Week-over-week statistics for students and teachers.

Everything here is derived from real evidence tables (attempts, submissions, tutor messages/checks) and from the ranking
engine's `as_of` time travel - nothing is invented. Privacy rule: class-level averages are only returned when the class
has at least MIN_GROUP students, and a student payload never contains another student's name or score.
"""
from datetime import timedelta

import ranking as rk

MIN_GROUP = 5
COMP_LABEL = {"tests": "Test results", "understanding": "Understanding", "growth": "Personal growth",
              "assignments": "Assignments", "participation": "Participation"}
COMP_TIP = {"tests": "Practice your weakest topics, then retake available tests.",
            "understanding": "Answer the AI tutor's understanding checks - they count as evidence.",
            "growth": "Beat your previous test score - growth rewards improvement, not just level.",
            "assignments": "Submit homework before the deadline: each late day costs 10%.",
            "participation": "Complete more exercise sets - every activity counts equally."}


def _iso(d):
    return d.replace(microsecond=0).isoformat()


def _in(ids):
    return ",".join("?" * len(ids))


def window(db, sids, cs, start, end):
    """Learning activity of `sids` in [start, end). start/end are ISO strings."""
    if not sids:
        return {"questions": 0, "quizzes": 0, "avg_score": None, "check_pass": None, "assignments": 0, "active_days": 0, "active_students": 0, "events": 0}
    ph, a = _in(sids), tuple(sids)
    msgs = db.execute(f"SELECT student_id, created ts FROM tutor_messages WHERE role='student' AND cs_id=? AND student_id IN ({ph}) AND created>=? AND created<?",
                      (cs,) + a + (start, end)).fetchall()
    chk = db.execute(f"SELECT student_id, created ts, passed FROM tutor_checks WHERE cs_id=? AND student_id IN ({ph}) AND created>=? AND created<?",
                     (cs,) + a + (start, end)).fetchall()
    att = db.execute(f"""SELECT a.student_id, a.submitted_at ts, a.score_pct FROM attempts a JOIN tests t ON t.id=a.test_id
                         WHERE t.cs_id=? AND a.student_id IN ({ph}) AND a.submitted_at>=? AND a.submitted_at<?""", (cs,) + a + (start, end)).fetchall()
    sub = db.execute(f"""SELECT s.student_id, s.submitted_at ts, s.score*100.0/x.max_score pct FROM submissions s JOIN assignments x ON x.id=s.assignment_id
                         WHERE x.cs_id=? AND s.student_id IN ({ph}) AND s.submitted_at>=? AND s.submitted_at<?""", (cs,) + a + (start, end)).fetchall()
    ev = [(r["student_id"], r["ts"][:10]) for r in list(msgs) + list(chk) + list(att) + list(sub)]
    scores = [r["score_pct"] for r in att]
    return {
        "questions": len(msgs), "quizzes": len(att), "avg_score": round(sum(scores) / len(scores), 1) if scores else None,
        "check_pass": round(sum(r["passed"] for r in chk) / len(chk) * 100) if chk else None,
        "assignments": len(sub), "active_days": len({d for _, d in ev}) if len(sids) == 1 else None,
        "active_students": len({s for s, _ in ev}), "events": len(ev),
    }


def daily(db, sids, cs, now, days=14):
    """Event counts per calendar day for the last `days` days (oldest first)."""
    if not sids:
        return [0] * days
    start = _iso((now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0))
    end = _iso(now + timedelta(seconds=1))
    ph, a = _in(sids), tuple(sids)
    ts = []
    for sql, extra in (
        (f"SELECT created ts FROM tutor_messages WHERE role='student' AND cs_id=? AND student_id IN ({ph}) AND created>=? AND created<?", True),
        (f"SELECT created ts FROM tutor_checks WHERE cs_id=? AND student_id IN ({ph}) AND created>=? AND created<?", True),
        (f"SELECT a.submitted_at ts FROM attempts a JOIN tests t ON t.id=a.test_id WHERE t.cs_id=? AND a.student_id IN ({ph}) AND a.submitted_at>=? AND a.submitted_at<?", True),
        (f"SELECT s.submitted_at ts FROM submissions s JOIN assignments x ON x.id=s.assignment_id WHERE x.cs_id=? AND s.student_id IN ({ph}) AND s.submitted_at>=? AND s.submitted_at<?", True),
    ):
        ts += [r["ts"][:10] for r in db.execute(sql, (cs,) + a + (start, end)).fetchall()]
    out = []
    for i in range(days):
        d = (now - timedelta(days=days - 1 - i)).date().isoformat()
        out.append(sum(1 for x in ts if x == d))
    return out


def _week_bars(counts, now):
    """Align the last 14 daily counts into this-week vs last-week pairs, labelled by weekday of this week's day."""
    bars = []
    for i in range(7):
        day = now - timedelta(days=6 - i)
        bars.append({"label": day.strftime("%a"), "this": counts[7 + i], "last": counts[i]})
    return bars


def _topic_rows(now_m, prev_m, class_m, show_class):
    rows = []
    for t, v in now_m.items():
        if v["mastery"] is None:
            continue
        prev = (prev_m.get(t) or {}).get("mastery")
        rows.append({"topic": t, "mastery": v["mastery"], "prev": prev, "delta": None if prev is None else v["mastery"] - prev,
                     "class_avg": class_m.get(t) if show_class else None,
                     "level": "strength" if v["mastery"] >= 75 else "weak" if v["mastery"] < 50 else "developing"})
    rows.sort(key=lambda r: r["mastery"], reverse=True)
    return rows


def student_stats(db, sid, cs, now):
    t7, t14 = _iso(now - timedelta(days=7)), _iso(now - timedelta(days=14))
    end = _iso(now + timedelta(seconds=1))
    ranking = rk.class_ranking(db, cs)
    size = len(ranking)
    show_class = size >= MIN_GROUP
    mine = next(r for r in ranking if r["student_id"] == sid)
    prev_rank = rk.class_ranking(db, cs, as_of=t7)
    pm = next(r for r in prev_rank if r["student_id"] == sid)

    # rank & score trend: five weekly snapshots (real recomputation from evidence available at that time)
    snaps = []
    for k in range(4, -1, -1):
        as_of = _iso(now - timedelta(days=7 * k))
        rows = ranking if k == 0 else rk.class_ranking(db, cs, as_of=as_of)
        me_ = next(r for r in rows if r["student_id"] == sid)
        has = me_["overall"] is not None
        snaps.append({"label": "Now" if k == 0 else f"{k}w ago", "rank": me_["rank"] if has else None, "overall": me_["overall"]})

    # score timeline: you vs class average (aggregate only)
    tl = []
    for r in rk.timeline(db, sid, cs):
        avg = None
        if show_class:
            latest = {}
            for x in db.execute("SELECT student_id, score_pct FROM attempts WHERE test_id=? ORDER BY submitted_at", (r["tid"],)).fetchall():
                latest[x["student_id"]] = x["score_pct"]
            avg = round(sum(latest.values()) / len(latest), 1) if len(latest) >= MIN_GROUP else None
        tl.append({"title": r["title"], "kind": r["kind"], "difficulty": r["difficulty"], "score": r["score_pct"], "class_avg": avg, "at": r["submitted_at"]})

    topics = _topic_rows(rk.topic_mastery(db, sid, cs), rk.topic_mastery(db, sid, cs, as_of=t7),
                         rk.class_topic_mastery(db, cs) if show_class else {}, show_class)

    # contribution of every component to the overall score (after weight re-normalisation)
    comps = mine["components"]
    avail = {k: v for k, v in comps.items() if v is not None}
    tw = sum(rk.WEIGHTS[k] for k in avail) or 1
    contrib = []
    for k, w in rk.WEIGHTS.items():
        v = comps.get(k)
        eff = w / tw if v is not None else 0
        contrib.append({"key": k, "label": COMP_LABEL[k], "score": v, "weight": round(w * 100), "eff_weight": round(eff * 100, 1),
                        "points": None if v is None else round(v * eff, 1), "max_points": round(eff * 100, 1),
                        "headroom": None if v is None else round((100 - v) * eff, 1), "tip": COMP_TIP[k]})
    opp = max((c for c in contrib if c["headroom"] is not None), key=lambda c: c["headroom"], default=None)

    above = next((r for r in ranking if r["rank"] == mine["rank"] - 1), None)
    below = next((r for r in ranking if r["rank"] == mine["rank"] + 1), None)
    gap = {"to_next": round(above["overall"] - mine["overall"], 1) if above and mine["overall"] is not None and above["overall"] is not None else None,
           "lead": round(mine["overall"] - below["overall"], 1) if below and mine["overall"] is not None and below["overall"] is not None else None}

    this_w, last_w = window(db, [sid], cs, t7, end), window(db, [sid], cs, t14, t7)
    counts = daily(db, [sid], cs, now)

    rank_delta = None if pm["overall"] is None else pm["rank"] - mine["rank"]          # positive = moved up
    score_delta = None if pm["overall"] is None or mine["overall"] is None else round(mine["overall"] - pm["overall"], 1)

    ins = []
    if rank_delta is not None:
        if rank_delta > 0:
            ins.append({"type": "up", "text": f"You moved up {rank_delta} place{'s' if rank_delta > 1 else ''} since last week."})
        elif rank_delta < 0:
            ins.append({"type": "down", "text": f"You dropped {-rank_delta} place{'s' if rank_delta < -1 else ''} since last week - small steps bring it back."})
        else:
            ins.append({"type": "flat", "text": "Your rank is unchanged since last week."})
    gain = [t for t in topics if t["delta"] is not None and t["delta"] > 0]
    loss = [t for t in topics if t["delta"] is not None and t["delta"] < 0]
    if gain:
        b = max(gain, key=lambda t: t["delta"])
        ins.append({"type": "up", "text": f"Best progress: {b['topic']} (+{b['delta']} points of mastery this week)."})
    if loss:
        b = min(loss, key=lambda t: t["delta"])
        ins.append({"type": "down", "text": f"{b['topic']} slipped {-b['delta']} points - worth a quick review with the tutor."})
    weak = [t for t in topics if t["level"] == "weak"]
    if weak:
        ins.append({"type": "tip", "text": f"Focus topic: {weak[-1]['topic']} ({weak[-1]['mastery']}% mastery). Try a practice quiz."})
    if opp:
        ins.append({"type": "tip", "text": f"Biggest opportunity: {opp['label']} - up to +{opp['headroom']} points. {opp['tip']}"})
    if mine["provisional"]:
        ins.append({"type": "flat", "text": f"Your ranking is provisional ({mine['completeness']}% evidence) until every component has data."})

    return {
        "overall": mine["overall"], "prev_overall": pm["overall"], "score_delta": score_delta,
        "rank": mine["rank"], "prev_rank": pm["rank"] if pm["overall"] is not None else None, "rank_delta": rank_delta, "class_size": size,
        "percentile": round((size - mine["rank"] + 1) / size * 100) if size else None,
        "provisional": mine["provisional"], "completeness": mine["completeness"], "growth_pct": mine["growth_pct"], "gap": gap,
        "snapshots": snaps, "timeline": tl, "topics": topics, "contributions": contrib, "opportunity": opp and opp["key"],
        "weekly": {"this": this_w, "last": last_w}, "daily": _week_bars(counts, now), "insights": ins, "show_class": show_class,
    }


def class_stats(db, cs, now):
    t7, t14 = _iso(now - timedelta(days=7)), _iso(now - timedelta(days=14))
    end = _iso(now + timedelta(seconds=1))
    ranking = rk.class_ranking(db, cs)
    prev = {r["student_id"]: r for r in rk.class_ranking(db, cs, as_of=t7)}
    sids = [r["student_id"] for r in ranking]
    this_w, last_w = window(db, sids, cs, t7, end), window(db, sids, cs, t14, t7)

    def mean(rows):
        v = [r["overall"] for r in rows if r["overall"] is not None]
        return round(sum(v) / len(v), 1) if v else None

    trend = []
    for k in range(4, -1, -1):
        rows = ranking if k == 0 else rk.class_ranking(db, cs, as_of=_iso(now - timedelta(days=7 * k)))
        trend.append({"label": "Now" if k == 0 else f"{k}w ago", "avg": mean(rows)})

    def groups(rows):
        g = {"advanced": 0, "progressing": 0, "needs_support": 0}
        for r in rows:
            if r["overall"] is not None:
                g[r["group"]] += 1
        return g

    movers = []
    for r in ranking:
        p = prev.get(r["student_id"])
        if p and p["overall"] is not None and r["overall"] is not None:
            movers.append({"student_id": r["student_id"], "name": r["name"], "rank": r["rank"], "prev_rank": p["rank"], "rank_delta": p["rank"] - r["rank"],
                           "score": r["overall"], "score_delta": round(r["overall"] - p["overall"], 1)})
    movers.sort(key=lambda m: m["score_delta"], reverse=True)

    cur_t, prev_t = rk.class_topic_mastery(db, cs), rk.class_topic_mastery(db, cs, as_of=t7)
    topics = [{"topic": t, "now": v, "prev": prev_t.get(t), "delta": None if prev_t.get(t) is None else v - prev_t[t]} for t, v in cur_t.items()]
    topics.sort(key=lambda x: x["now"])

    quiet = []
    for r in ranking:
        w = window(db, [r["student_id"]], cs, t7, end)
        if w["events"] == 0:
            quiet.append({"student_id": r["student_id"], "name": r["name"]})

    return {
        "size": len(ranking), "weekly": {"this": this_w, "last": last_w}, "daily": _week_bars(daily(db, sids, cs, now), now),
        "avg_trend": trend, "groups": {"now": groups(ranking), "prev": groups(list(prev.values()))},
        "risers": [m for m in movers if m["score_delta"] > 0][:3], "fallers": [m for m in reversed(movers) if m["score_delta"] < 0][:3],
        "topics": topics, "quiet": quiet,
    }
