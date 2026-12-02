"""Ustoz Radar API. Run: uvicorn main:app --reload --port 8000  (from /backend)
DEMO AUTH: the frontend sends X-User-Id; there is no password login (see HANDOFF.md -> known gaps)."""
import json
import os
import random
from datetime import datetime, timedelta

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import db as dbm
import llm
import ranking as rk
import stats as wk
import userprofile as prf

app = FastAPI(title="Ustoz Radar")
DB = dbm.init_if_empty()
FRONT = os.path.join(os.path.dirname(__file__), "..", "frontend")
FLAG_BELOW = 0.70


def now():
    return datetime.utcnow()


def iso(d):
    return d.replace(microsecond=0).isoformat()


def rows(q, *a):
    return [dict(r) for r in DB.execute(q, a).fetchall()]


def me(x_user_id: int = Header(default=5)):
    u = DB.execute("SELECT * FROM users WHERE id=?", (x_user_id,)).fetchone()
    if not u:
        raise HTTPException(401, "unknown user")
    return dict(u)


def need(user, role):
    if user["role"] != role:
        raise HTTPException(403, f"{role} only")


def teacher_owns(user, cs):
    r = DB.execute("SELECT 1 FROM class_subjects WHERE id=? AND teacher_id=?", (cs, user["id"])).fetchone()
    if not r:
        raise HTTPException(403, "not your class")  # teachers only access assigned classes


def student_cs(sid):
    return rows("""SELECT cs.id, cs.subject, c.name class_name, u.name teacher FROM class_subjects cs
                   JOIN classes c ON c.id=cs.class_id JOIN enrollments e ON e.class_id=c.id
                   JOIN users u ON u.id=cs.teacher_id WHERE e.student_id=?""", sid)


def notify(uid, text):
    DB.execute("INSERT INTO notifications(user_id,text,created) VALUES(?,?,?)", (uid, text, iso(now())))


def test_status(t, sid):
    used = DB.execute("SELECT COUNT(*) FROM attempts WHERE test_id=? AND student_id=?", (t["id"], sid)).fetchone()[0]
    ext = DB.execute("SELECT until FROM extensions WHERE test_id=? AND student_id=?", (t["id"], sid)).fetchone()
    due = datetime.fromisoformat(ext["until"] if ext else t["due"])
    opens = datetime.fromisoformat(t["opens"])
    if used >= t["max_attempts"]:
        st = "completed"
    elif now() < opens:
        st = "upcoming"
    elif now() > due:
        st = "closed"
    else:
        st = "available"
    return st, used, iso(due)


# ================================================================== general
@app.get("/api/meta")
def meta():
    return {"llm_mode": llm.mode(), "users": rows("SELECT id,name,role,lang FROM users ORDER BY role='student', role, id")}


@app.get("/api/notifications")
def notifications(u=Depends(me)):
    return rows("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 20", u["id"])


# ================================================================== student
def recommendations(sid, cs_list):
    recs = []
    for cs in cs_list:
        for topic, v in sorted(rk.topic_mastery(DB, sid, cs["id"]).items(), key=lambda x: x[1]["mastery"] if x[1]["mastery"] is not None else 101)[:1]:
            if v["mastery"] is not None and v["mastery"] < 70:
                recs.append({"cs_id": cs["id"], "subject": cs["subject"], "topic": topic, "mastery": v["mastery"],
                             "text": f"Practice '{topic}' ({cs['subject']}) - mastery {v['mastery']}%"})
    return recs


@app.get("/api/student/dashboard")
def student_dashboard(u=Depends(me)):
    need(u, "student")
    sid = u["id"]
    subjects, timeline = [], []
    for cs in student_cs(sid):
        d = rk.student_subject(DB, sid, cs["id"])
        ranking = rk.class_ranking(DB, cs["id"])
        rank = next((r["rank"] for r in ranking if r["student_id"] == sid), None)
        size = len(ranking)
        pw = next((r for r in rk.class_ranking(DB, cs["id"], as_of=iso(now() - timedelta(days=7))) if r["student_id"] == sid), None)
        has_prev = pw is not None and pw["overall"] is not None
        subjects.append({**cs, **{k: d[k] for k in ("components", "overall", "provisional", "missing", "completeness", "growth_pct")}, "rank": rank, "class_size": size,
                         "rank_delta": pw["rank"] - rank if has_prev else None,
                         "score_delta": round(d["overall"] - pw["overall"], 1) if has_prev and d["overall"] is not None else None})
        for t in rows("SELECT * FROM tests WHERE cs_id=? AND kind='official' AND status='published'", cs["id"]):
            st, used, due = test_status(t, sid)
            timeline.append({"kind": "test", "id": t["id"], "title": t["title"], "subject": cs["subject"], "due": due, "status": st, "difficulty": t["difficulty"]})
        for a in rows("SELECT * FROM assignments WHERE cs_id=?", cs["id"]):
            sub = DB.execute("SELECT 1 FROM submissions WHERE assignment_id=? AND student_id=?", (a["id"], sid)).fetchone()
            timeline.append({"kind": "assignment", "id": a["id"], "title": a["title"], "subject": cs["subject"], "due": a["due"], "status": "completed" if sub else ("overdue" if datetime.fromisoformat(a["due"]) < now() else "available")})
    timeline.sort(key=lambda x: x["due"], reverse=True)
    return {"student": u["name"], "subjects": subjects, "timeline": timeline, "recommendations": recommendations(sid, student_cs(sid))}


@app.get("/api/student/subject/{cs}")
def student_subject(cs: int, u=Depends(me)):
    need(u, "student")
    if cs not in [c["id"] for c in student_cs(u["id"])]:
        raise HTTPException(403, "not enrolled")
    tests = []
    for t in rows("SELECT * FROM tests WHERE cs_id=? AND status='published' AND (owner_student_id IS NULL OR owner_student_id=?) ORDER BY id DESC", cs, u["id"]):
        st, used, due = test_status(t, u["id"])
        tests.append({**t, "state": st, "attempts_used": used, "due": due})
    d = rk.student_subject(DB, u["id"], cs)
    return {"info": rows("SELECT cs.id, cs.subject, c.name class_name FROM class_subjects cs JOIN classes c ON c.id=cs.class_id WHERE cs.id=?", cs)[0],
            "materials": rows("SELECT id,topic,title,content,version FROM materials WHERE cs_id=? AND approved=1 ORDER BY topic", cs),
            "tests": tests, "progress": d, "mastery": rk.topic_mastery(DB, u["id"], cs),
            "rank": next((r["rank"] for r in rk.class_ranking(DB, cs) if r["student_id"] == u["id"]), None), "class_size": len(rk.class_ranking(DB, cs))}


@app.get("/api/student/stats/{cs}")
def student_stats(cs: int, u=Depends(me)):
    """Own scores, ranking, topic strengths/weaknesses, growth and week-over-week comparison. Never exposes other students."""
    need(u, "student")
    if cs not in [c["id"] for c in student_cs(u["id"])]:
        raise HTTPException(403, "not enrolled")
    return wk.student_stats(DB, u["id"], cs, now())


@app.get("/api/teacher/stats/{cs}")
def teacher_stats(cs: int, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, cs)
    return wk.class_stats(DB, cs, now())


class ChatIn(BaseModel):
    cs_id: int
    message: str
    lang: str = "uz"
    history: list = []


@app.post("/api/tutor/chat")
def tutor_chat(b: ChatIn, u=Depends(me)):
    need(u, "student")
    mats = rows("SELECT topic, content FROM materials WHERE cs_id=? AND approved=1", b.cs_id)
    out = llm.tutor(b.message, b.lang, mats, b.history)
    for role, content in (("student", b.message), ("tutor", out["reply"])):
        DB.execute("INSERT INTO tutor_messages(student_id,cs_id,role,content,topic,created) VALUES(?,?,?,?,?,?)", (u["id"], b.cs_id, role, content, out["topic"], iso(now())))
    DB.commit()
    return out


class CheckIn(BaseModel):
    cs_id: int
    topic: str
    question: str
    answer: str


@app.post("/api/tutor/check")
def tutor_check(b: CheckIn, u=Depends(me)):
    """AI tutor understanding check -> becomes evidence in the understanding score (25% of understanding)."""
    need(u, "student")
    m = DB.execute("SELECT content FROM materials WHERE cs_id=? AND topic=? AND approved=1", (b.cs_id, b.topic)).fetchone()
    res = llm.judge_check(b.topic, b.question, b.answer, m["content"] if m else "")
    DB.execute("INSERT INTO tutor_checks(student_id,cs_id,topic,passed,created) VALUES(?,?,?,?,?)", (u["id"], b.cs_id, b.topic, int(res["passed"]), iso(now())))
    DB.commit()
    return res


@app.post("/api/student/practice/{cs}")
def make_practice(cs: int, u=Depends(me)):
    """Personalised practice quiz on weak topics. Does NOT affect ranking (kind='practice')."""
    need(u, "student")
    return _practice(u["id"], cs)


def _practice(sid, cs, topic=None):
    subj = DB.execute("SELECT subject FROM class_subjects WHERE id=?", (cs,)).fetchone()["subject"]
    mastery = rk.topic_mastery(DB, sid, cs)
    weak = [topic] if topic else [t for t, v in sorted(mastery.items(), key=lambda x: x[1]["mastery"] or 0) if (v["mastery"] or 0) < 70][:2] or list(mastery)[:1]
    qs, _ = llm.generate_test(subj, weak, 4, rows("SELECT topic, content FROM materials WHERE cs_id=?", cs))
    cur = DB.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,owner_student_id,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                     (cs, f"Practice: {', '.join(weak)}", "easy", "practice", "published", None, 99, iso(now() - timedelta(hours=1)), iso(now() + timedelta(days=30)), sid, iso(now())))
    _insert_questions(cur.lastrowid, qs)
    DB.commit()
    return {"test_id": cur.lastrowid, "topics": weak}


# ---------------------------------------------------------------- test taking
def _insert_questions(test_id, qs):
    for q in qs:
        DB.execute("INSERT INTO questions(test_id,qtype,topic,text,options,answer,points,explanation,keywords,misconceptions) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (test_id, q["qtype"], q["topic"], q["text"], json.dumps(q.get("options")) if q.get("options") else None, q["answer"], q.get("points", 1),
                    q.get("explanation", ""), json.dumps(q.get("keywords")) if q.get("keywords") else None,
                    json.dumps(q["misconceptions"]) if q.get("misconceptions") else None))


def _check_access(t, u):
    if not t or t["status"] != "published":
        raise HTTPException(404, "test not found")
    if t["owner_student_id"] and t["owner_student_id"] != u["id"]:
        raise HTTPException(403, "not your practice")
    if u["id"] not in [r["student_id"] for r in rows("SELECT e.student_id FROM enrollments e JOIN class_subjects cs ON cs.class_id=e.class_id WHERE cs.id=?", t["cs_id"])]:
        raise HTTPException(403, "not enrolled")


def _questions_for(t, sid):
    qs = rows("SELECT id,qtype,topic,text,options,points FROM questions WHERE test_id=?", t["id"])
    rnd = random.Random(sid * 1000 + t["id"])       # same questions, per-student order of questions and options
    rnd.shuffle(qs)
    for q in qs:
        q["options"] = json.loads(q["options"]) if q["options"] else None
        if q["options"] and q["qtype"] == "mcq":
            rnd.shuffle(q["options"])
    return qs


@app.post("/api/tests/{tid}/start")
def start_test(tid: int, u=Depends(me)):
    need(u, "student")
    t = DB.execute("SELECT * FROM tests WHERE id=?", (tid,)).fetchone()
    t = dict(t) if t else None
    _check_access(t, u)
    st, used, due = test_status(t, u["id"])
    if st != "available":
        raise HTTPException(400, f"test is {st}")
    d = DB.execute("SELECT * FROM drafts WHERE test_id=? AND student_id=?", (tid, u["id"])).fetchone()
    if not d:
        DB.execute("INSERT INTO drafts VALUES(?,?,?,?)", (tid, u["id"], "{}", iso(now())))
        DB.commit()
        d = DB.execute("SELECT * FROM drafts WHERE test_id=? AND student_id=?", (tid, u["id"])).fetchone()
    deadline = None
    if t["time_limit_min"]:
        deadline = iso(datetime.fromisoformat(d["started_at"]) + timedelta(minutes=t["time_limit_min"]))
    return {"test": {"id": t["id"], "title": t["title"], "difficulty": t["difficulty"], "kind": t["kind"], "time_limit_min": t["time_limit_min"]},
            "questions": _questions_for(t, u["id"]), "saved": json.loads(d["answers"]), "deadline": deadline, "server_time": iso(now())}


class AnswersIn(BaseModel):
    answers: dict


@app.post("/api/tests/{tid}/save")
def save_test(tid: int, b: AnswersIn, u=Depends(me)):
    need(u, "student")
    DB.execute("UPDATE drafts SET answers=? WHERE test_id=? AND student_id=?", (json.dumps(b.answers), tid, u["id"]))
    DB.commit()
    return {"ok": True}


def _norm(s):
    return " ".join(str(s).strip().lower().split())


@app.post("/api/tests/{tid}/submit")
def submit_test(tid: int, b: AnswersIn, u=Depends(me)):
    need(u, "student")
    t = dict(DB.execute("SELECT * FROM tests WHERE id=?", (tid,)).fetchone())
    _check_access(t, u)
    d = DB.execute("SELECT * FROM drafts WHERE test_id=? AND student_id=?", (tid, u["id"])).fetchone()
    if not d:
        raise HTTPException(400, "start the test first")
    if t["time_limit_min"] and now() > datetime.fromisoformat(d["started_at"]) + timedelta(minutes=t["time_limit_min"] + 1):
        raise HTTPException(400, "time is over")
    used = DB.execute("SELECT COUNT(*) FROM attempts WHERE test_id=? AND student_id=?", (tid, u["id"])).fetchone()[0]
    cur = DB.execute("INSERT INTO attempts(test_id,student_id,score_pct,submitted_at,attempt_no) VALUES(?,?,0,?,?)", (tid, u["id"], iso(now()), used + 1))
    aid = cur.lastrowid
    got = tot = 0
    review = []
    for q in DB.execute("SELECT * FROM questions WHERE test_id=?", (tid,)).fetchall():
        ans = str(b.answers.get(str(q["id"]), ""))
        conf, flagged, status, fb = None, 0, "auto", q["explanation"] or ""
        if q["qtype"] == "written":
            g = llm.grade_written(q["text"], q["answer"], json.loads(q["keywords"]) if q["keywords"] else None, ans)
            ok, conf, fb = g["score"], g["confidence"], g["feedback"]
            if conf < FLAG_BELOW:
                flagged, status = 1, "flagged"
        else:
            ok = 1.0 if _norm(ans) == _norm(q["answer"]) else 0.0
        aa = DB.execute("INSERT INTO attempt_answers(attempt_id,question_id,answer,correct,ai_confidence,flagged,status,feedback) VALUES(?,?,?,?,?,?,?,?)", (aid, q["id"], ans, ok, conf, flagged, status, fb)).lastrowid
        got += ok * q["points"]; tot += q["points"]
        review.append({"answer_id": aa, "qtype": q["qtype"], "question": q["text"], "topic": q["topic"], "your_answer": ans, "correct_answer": q["answer"], "score": ok, "explanation": q["explanation"], "feedback": fb, "flagged": bool(flagged)})
    pct = round(100 * got / tot, 1) if tot else 0
    DB.execute("UPDATE attempts SET score_pct=? WHERE id=?", (pct, aid))
    DB.execute("DELETE FROM drafts WHERE test_id=? AND student_id=?", (tid, u["id"]))
    for r in DB.execute("SELECT u.id FROM class_subjects cs JOIN users u ON u.id=cs.teacher_id WHERE cs.id=?", (t["cs_id"],)):
        pass
    par = [r[0] for r in DB.execute("SELECT parent_id FROM parent_links WHERE student_id=?", (u["id"],))]
    for p in par:
        notify(p, f"{u['name']} completed '{t['title']}': {pct}%")
    DB.commit()
    weak = sorted({r["topic"] for r in review if r["score"] < 0.5})
    return {"score_pct": pct, "counts_for_ranking": t["kind"] == "official", "review": review, "weak_topics": weak,
            "recommendations": [f"Revisit the lesson '{w}' and take a personalised practice quiz." for w in weak]}


@app.post("/api/answers/{aid}/challenge")
def challenge(aid: int, u=Depends(me)):
    need(u, "student")
    own = DB.execute("SELECT 1 FROM attempt_answers aa JOIN attempts a ON a.id=aa.attempt_id WHERE aa.id=? AND a.student_id=?", (aid, u["id"])).fetchone()
    if not own:
        raise HTTPException(403, "not your answer")
    DB.execute("UPDATE attempt_answers SET status='challenged', flagged=1 WHERE id=?", (aid,))
    DB.commit()
    return {"ok": True}


# ================================================================== teacher
@app.get("/api/teacher/overview")
def teacher_overview(u=Depends(me)):
    need(u, "teacher")
    out = []
    for cs in rows("SELECT cs.id, cs.subject, c.name class_name FROM class_subjects cs JOIN classes c ON c.id=cs.class_id WHERE cs.teacher_id=?", u["id"]):
        rk_rows = rk.class_ranking(DB, cs["id"])
        vals = [r["overall"] for r in rk_rows if r["overall"] is not None]
        cm = rk.class_topic_mastery(DB, cs["id"])
        trend = []
        for k in range(4, -1, -1):
            rr = rk_rows if k == 0 else rk.class_ranking(DB, cs["id"], as_of=iso(now() - timedelta(days=7 * k)))
            v = [r["overall"] for r in rr if r["overall"] is not None]
            trend.append(round(sum(v) / len(v), 1) if v else None)
        out.append({**cs, "students": len(rk_rows), "average": round(sum(vals) / len(vals), 1) if vals else None,
                    "trend": trend, "avg_prev": trend[3],
                    "alerts": len(rk.alerts_for(DB, cs["id"])), "weak_topics": sorted(cm.items(), key=lambda x: x[1])[:2],
                    "flagged": DB.execute("SELECT COUNT(*) FROM attempt_answers aa JOIN attempts a ON a.id=aa.attempt_id JOIN tests t ON t.id=a.test_id WHERE t.cs_id=? AND aa.flagged=1 AND aa.status IN ('flagged','challenged')", (cs["id"],)).fetchone()[0]})
    return {"classes": out, "notifications": rows("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 5", u["id"])}


@app.get("/api/teacher/class/{cs}")
def teacher_class(cs: int, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, cs)
    table = rk.class_ranking(DB, cs)
    groups = {g: sum(1 for r in table if r["group"] == g) for g in ("advanced", "progressing", "needs_support")}
    cm = rk.class_topic_mastery(DB, cs)
    subj = DB.execute("SELECT subject FROM class_subjects WHERE id=?", (cs,)).fetchone()["subject"]
    tutor_summary = rows("""SELECT topic, COUNT(*) questions, COUNT(DISTINCT student_id) students FROM tutor_messages
                            WHERE cs_id=? AND role='student' AND topic IS NOT NULL GROUP BY topic""", cs)   # summaries only, never full chats
    return {"subject": subj, "table": [{k: r[k] for k in ("student_id", "name", "rank", "overall", "components", "provisional", "completeness", "group", "growth_pct")} for r in table],
            "groups": groups, "topic_mastery": cm, "parallel": rk.parallel_comparison(DB, cs),
            "recommendations": llm.teaching_recs(subj, cm, groups), "tutor_summary": tutor_summary,
            "materials": rows("SELECT id,topic,title,version,approved FROM materials WHERE cs_id=? ORDER BY topic, version DESC", cs),
            "tests": rows("SELECT id,title,difficulty,kind,status,due,max_attempts FROM tests WHERE cs_id=? AND owner_student_id IS NULL ORDER BY id DESC", cs)}


@app.get("/api/teacher/student/{sid}/{cs}")
def teacher_student(sid: int, cs: int, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, cs)
    return {"name": DB.execute("SELECT name FROM users WHERE id=?", (sid,)).fetchone()["name"], "progress": rk.student_subject(DB, sid, cs), "mastery": rk.topic_mastery(DB, sid, cs),
            "observations": rows("SELECT criterion, level, created FROM observations WHERE student_id=? AND cs_id=?", sid, cs)}


@app.get("/api/teacher/alerts")
def teacher_alerts(u=Depends(me)):
    need(u, "teacher")
    out = []
    for cs in rows("SELECT id FROM class_subjects WHERE teacher_id=?", u["id"]):
        out += rk.alerts_for(DB, cs["id"])
    for a in out:
        a["tracking"] = rows("SELECT i.id, i.topic, i.created, (SELECT score_pct FROM attempts WHERE test_id=i.test_id AND student_id=i.student_id ORDER BY id DESC LIMIT 1) result FROM interventions i WHERE i.student_id=? AND i.cs_id=?", a["student_id"], a["cs_id"])
    return out


class IntervIn(BaseModel):
    student_id: int
    cs_id: int
    topic: str | None = None


@app.post("/api/teacher/intervene")
def intervene(b: IntervIn, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, b.cs_id)
    p = _practice(b.student_id, b.cs_id, b.topic)
    DB.execute("INSERT INTO interventions(student_id,cs_id,topic,test_id,created) VALUES(?,?,?,?,?)", (b.student_id, b.cs_id, b.topic, p["test_id"], iso(now())))
    notify(b.student_id, f"Your teacher assigned targeted practice: {b.topic or 'weak topics'}")
    DB.commit()
    return {"ok": True, **p}


class DraftIn(BaseModel):
    cs_id: int
    topics: list[str]
    n: int = 6
    lang: str = "en"


@app.post("/api/teacher/tests/draft")
def draft_test(b: DraftIn, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, b.cs_id)
    subj = DB.execute("SELECT subject FROM class_subjects WHERE id=?", (b.cs_id,)).fetchone()["subject"]
    qs, src = llm.generate_test(subj, b.topics, b.n, rows("SELECT topic, content FROM materials WHERE cs_id=? AND approved=1", b.cs_id), b.lang)
    return {"questions": qs, "suggested_difficulty": llm.suggest_difficulty(qs), "source": src}


class PublishIn(BaseModel):
    cs_id: int
    title: str
    difficulty: str
    questions: list[dict]
    time_limit_min: int | None = 20
    max_attempts: int = 1
    due_days: int = 3
    start_now: bool = True


@app.post("/api/teacher/tests/publish")
def publish(b: PublishIn, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, b.cs_id)
    if b.difficulty not in rk.DIFF_W or not b.questions:
        raise HTTPException(400, "difficulty must be easy|medium|hard and questions required")
    cur = DB.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (b.cs_id, b.title, b.difficulty, "official", "published", b.time_limit_min, b.max_attempts, iso(now() if b.start_now else now() + timedelta(days=1)), iso(now() + timedelta(days=b.due_days)), iso(now())))
    _insert_questions(cur.lastrowid, b.questions)
    for r in DB.execute("SELECT e.student_id FROM enrollments e JOIN class_subjects cs ON cs.class_id=e.class_id WHERE cs.id=?", (b.cs_id,)).fetchall():
        notify(r[0], f"New test available: {b.title}")
    DB.commit()
    return {"test_id": cur.lastrowid}


@app.get("/api/teacher/flagged")
def flagged(u=Depends(me)):
    need(u, "teacher")
    return rows("""SELECT aa.id, aa.answer, aa.correct, aa.ai_confidence, aa.status, aa.feedback, q.text question, q.answer reference, q.points,
                   us.name student, t.title test FROM attempt_answers aa JOIN attempts a ON a.id=aa.attempt_id JOIN questions q ON q.id=aa.question_id
                   JOIN tests t ON t.id=a.test_id JOIN class_subjects cs ON cs.id=t.cs_id JOIN users us ON us.id=a.student_id
                   WHERE cs.teacher_id=? AND aa.status IN ('flagged','challenged') ORDER BY aa.id DESC""", u["id"])


class ReviewIn(BaseModel):
    score: float


@app.post("/api/teacher/review/{aid}")
def review(aid: int, b: ReviewIn, u=Depends(me)):
    """Teacher decision is final; recomputes the attempt score so the ranking updates in real time."""
    need(u, "teacher")
    owns = DB.execute("""SELECT 1 FROM attempt_answers aa JOIN attempts a ON a.id=aa.attempt_id JOIN tests t ON t.id=a.test_id
                         JOIN class_subjects cs ON cs.id=t.cs_id WHERE aa.id=? AND cs.teacher_id=?""", (aid, u["id"])).fetchone()
    if not owns:
        raise HTTPException(403, "not your class")
    DB.execute("UPDATE attempt_answers SET correct=?, status='reviewed', flagged=0 WHERE id=?", (max(0, min(1, b.score)), aid))
    att = DB.execute("SELECT attempt_id FROM attempt_answers WHERE id=?", (aid,)).fetchone()["attempt_id"]
    r = DB.execute("SELECT SUM(aa.correct*q.points)*100.0/SUM(q.points) p FROM attempt_answers aa JOIN questions q ON q.id=aa.question_id WHERE aa.attempt_id=?", (att,)).fetchone()
    DB.execute("UPDATE attempts SET score_pct=? WHERE id=?", (round(r["p"], 1), att))
    DB.commit()
    return {"ok": True, "attempt_score": round(r["p"], 1)}


class ObsIn(BaseModel):
    student_id: int
    cs_id: int
    criterion: str = "Reasoning"
    level: int


@app.post("/api/teacher/observation")
def observation(b: ObsIn, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, b.cs_id)
    if not 1 <= b.level <= 4:
        raise HTTPException(400, "level 1-4 (Beginning..Advanced)")
    DB.execute("INSERT INTO observations(student_id,cs_id,criterion,level,created) VALUES(?,?,?,?,?)", (b.student_id, b.cs_id, b.criterion, b.level, iso(now())))
    DB.commit()
    return {"ok": True}


class MatIn(BaseModel):
    cs_id: int
    topic: str
    content: str


@app.post("/api/teacher/material")
def upload_material(b: MatIn, u=Depends(me)):
    """New version; students only see it after teacher approval (AI content must be reviewed)."""
    need(u, "teacher"); teacher_owns(u, b.cs_id)
    v = (DB.execute("SELECT MAX(version) FROM materials WHERE cs_id=? AND topic=?", (b.cs_id, b.topic)).fetchone()[0] or 0) + 1
    cur = DB.execute("INSERT INTO materials(cs_id,topic,title,content,version,approved,created) VALUES(?,?,?,?,?,0,?)", (b.cs_id, b.topic, b.topic, b.content, v, iso(now())))
    DB.commit()
    return {"id": cur.lastrowid, "version": v, "approved": False}


@app.post("/api/teacher/material/{mid}/approve")
def approve_material(mid: int, u=Depends(me)):
    need(u, "teacher")
    m = DB.execute("SELECT cs_id, topic FROM materials WHERE id=?", (mid,)).fetchone()
    if not m:
        raise HTTPException(404, "material not found")
    teacher_owns(u, m["cs_id"])
    DB.execute("UPDATE materials SET approved=0 WHERE cs_id=? AND topic=?", (m["cs_id"], m["topic"]))   # old versions kept for history, but hidden
    DB.execute("UPDATE materials SET approved=1 WHERE id=?", (mid,))
    DB.commit()
    return {"ok": True}


@app.get("/api/teacher/misconceptions/{cs}")
def teacher_misconceptions(cs: int, u=Depends(me)):
    need(u, "teacher"); teacher_owns(u, cs)
    return rk.misconceptions(DB, cs)


class RemedialIn(BaseModel):
    cs_id: int
    label: str


@app.post("/api/teacher/remedial")
def remedial(b: RemedialIn, u=Depends(me)):
    """One click: assign a personalised practice quiz (never affects ranking) to every student showing this misconception."""
    need(u, "teacher"); teacher_owns(u, b.cs_id)
    m = next((x for x in rk.misconceptions(DB, b.cs_id) if x["label"] == b.label), None)
    if not m:
        raise HTTPException(404, "misconception not found")
    for st in m["students"]:
        p = _practice(st["student_id"], b.cs_id, m["topic"])
        DB.execute("INSERT INTO interventions(student_id,cs_id,topic,test_id,note,created) VALUES(?,?,?,?,?,?)", (st["student_id"], b.cs_id, m["topic"], p["test_id"], b.label, iso(now())))
        notify(st["student_id"], f"Your teacher assigned practice on: {m['topic']}")
    DB.commit()
    return {"assigned": len(m["students"]), "topic": m["topic"]}


# ================================================================== parent
@app.get("/api/parent/dashboard")
def parent_dashboard(u=Depends(me)):
    need(u, "parent")
    kids = []
    for k in rows("SELECT u.id, u.name FROM parent_links p JOIN users u ON u.id=p.student_id WHERE p.parent_id=?", u["id"]):
        subs = []
        for cs in student_cs(k["id"]):
            d = rk.student_subject(DB, k["id"], cs["id"])
            m = rk.topic_mastery(DB, k["id"], cs["id"])
            subs.append({"subject": cs["subject"], "teacher_id": rows("SELECT teacher_id FROM class_subjects WHERE id=?", cs["id"])[0]["teacher_id"], "teacher": cs["teacher"], "overall": d["overall"], "provisional": d["provisional"],
                         "growth_pct": d["growth_pct"], "strengths": [t for t, v in m.items() if (v["mastery"] or 0) >= 80], "weak": [t for t, v in m.items() if v["mastery"] is not None and v["mastery"] < 60]})
        kids.append({**k, "subjects": subs})
    return {"children": kids, "notifications": rows("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 10", u["id"])}


class LinkIn(BaseModel):
    code: str


@app.post("/api/parent/link")
def parent_link(b: LinkIn, u=Depends(me)):
    need(u, "parent")
    r = DB.execute("SELECT student_id FROM parent_links WHERE code=?", (b.code.strip(),)).fetchone()
    if not r:
        raise HTTPException(404, "invalid code")
    DB.execute("INSERT INTO parent_links VALUES(?,?,?)", (u["id"], r["student_id"], b.code.strip()))
    DB.commit()
    return {"ok": True}


class ContactIn(BaseModel):
    teacher_id: int
    message: str


@app.post("/api/parent/contact")
def parent_contact(b: ContactIn, u=Depends(me)):
    need(u, "parent")
    notify(b.teacher_id, f"Parent {u['name']} requests a meeting: {b.message}")
    DB.commit()
    return {"ok": True}


# ================================================================== admin
@app.get("/api/admin/overview")
def admin_overview(u=Depends(me)):
    need(u, "admin")
    cls = []
    for cs in rows("SELECT cs.id, cs.subject, c.name class_name, us.name teacher FROM class_subjects cs JOIN classes c ON c.id=cs.class_id JOIN users us ON us.id=cs.teacher_id"):
        t = rk.class_ranking(DB, cs["id"])
        vals = [r["overall"] for r in t if r["overall"] is not None]
        cls.append({**cs, "students": len(t), "average": round(sum(vals) / len(vals), 1) if vals else None, "needs_support": sum(1 for r in t if r["group"] == "needs_support"),
                    "alerts": len(rk.alerts_for(DB, cs["id"])), "provisional": sum(1 for r in t if r["provisional"]), "weak_topics": sorted(rk.class_topic_mastery(DB, cs["id"]).items(), key=lambda x: x[1])[:1]})
    counts = {r: DB.execute("SELECT COUNT(*) FROM users WHERE role=?", (r,)).fetchone()[0] for r in ("student", "teacher", "parent")}
    teachers = rows("""SELECT us.name, (SELECT COUNT(*) FROM tests t JOIN class_subjects cs ON cs.id=t.cs_id WHERE cs.teacher_id=us.id AND t.kind='official') tests_created,
                       (SELECT COUNT(*) FROM materials m JOIN class_subjects cs ON cs.id=m.cs_id WHERE cs.teacher_id=us.id) materials FROM users us WHERE us.role='teacher'""")
    return {"counts": counts, "classes": cls, "teachers": teachers}


app.include_router(prf.make_router(DB, me, now, iso))
prf.setup(DB)


# ================================================================== static frontend
app.mount("/static", StaticFiles(directory=FRONT), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(FRONT, "index.html"))
