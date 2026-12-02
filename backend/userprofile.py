"""Profiles, avatars, personal to-do list and personal library (students + teachers)."""
import base64
import os
import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

import ranking as rk

FRONT = os.path.join(os.path.dirname(__file__), "..", "frontend")
MAX_AVATAR = 600_000  # bytes of base64 text
KINDS = ("material", "note", "link")

TABLES = """
CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY, bio TEXT DEFAULT '', phone TEXT DEFAULT '', email TEXT DEFAULT '',
  goal TEXT DEFAULT '', interests TEXT DEFAULT '', avatar TEXT, joined TEXT);
CREATE TABLE IF NOT EXISTS todos(id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, due TEXT, priority TEXT DEFAULT 'normal',
  done INTEGER DEFAULT 0, created TEXT, done_at TEXT);
CREATE TABLE IF NOT EXISTS library(id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, title TEXT, content TEXT, url TEXT,
  ref_id INTEGER, tag TEXT DEFAULT '', created TEXT, updated TEXT);
"""

SEED = {  # id: (bio, phone, email, goal, interests)
    1: ("School director. Believes data should help teachers teach, not replace them.", "+998 71 200 10 01", "u.sharipov@school.uz", "Every class using evidence-based interventions", "leadership, analytics"),
    2: ("Mathematics teacher, 12 years of experience. Loves turning mistakes into the best lesson.", "+998 90 111 22 33", "d.karimova@school.uz", "Close the Vieta's-theorem gap in 9-A this month", "olympiad maths, chess"),
    3: ("Physics teacher. Experiments first, formulas second.", "+998 91 222 33 44", "b.aliyev@school.uz", "Build a lab-based physics club", "robotics, astronomy"),
    20: ("Biology teacher and school garden coordinator.", "+998 93 333 44 55", "g.yuldasheva@school.uz", "Make every student able to explain photosynthesis in their own words", "ecology, microscopy"),
    4: ("Parent of Aziz.", "+998 97 444 55 66", "r.rakhimova@mail.uz", "", ""),
    5: ("9-A student. Likes physics demos and football. Wants to study engineering.", "", "aziz.r@student.uz", "Reach top 3 in Math by the end of term", "football, robotics, chess"),
    6: ("Loves reading and drawing diagrams.", "", "", "Improve Physics to 80%", "reading, art"),
    7: ("Debate club member.", "", "", "Finish all homework on time", "debate, music"),
}


def setup(db):
    db.executescript(TABLES)
    t = datetime.utcnow().replace(microsecond=0)
    for uid, (bio, ph, em, goal, intr) in SEED.items():
        db.execute("INSERT OR IGNORE INTO profiles(user_id,bio,phone,email,goal,interests,joined) VALUES(?,?,?,?,?,?,?)",
                   (uid, bio, ph, em, goal, intr, (t - timedelta(days=120)).isoformat()))
    # a few demo to-dos / library items for Aziz (5) and Dilnoza (2); only on a fresh seed
    if not db.execute("SELECT 1 FROM todos").fetchone():
        iso = lambda d: (t + timedelta(days=d)).isoformat()
        for uid, title, d, pr, done in [
            (5, "Re-read the Vieta's theorem notes", 1, "high", 0), (5, "Do 5 practice questions on quadratic equations", 2, "normal", 0),
            (5, "Ask the AI tutor about Newton's third law", 3, "normal", 0), (5, "Prepare lab report for Physics", 4, "low", 0),
            (5, "Finish Biology exercise set 2", -1, "normal", 1),
            (2, "Prepare targeted practice for Vieta's theorem", 1, "high", 0), (2, "Update Math 9-B materials", 3, "normal", 0),
            (2, "Parent meeting: Rahima Rakhimova", 5, "normal", 0), (3, "Order lab equipment", 6, "low", 0),
            (20, "Prepare a respiration vs photosynthesis comparison sheet", 2, "high", 0),
        ]:
            db.execute("INSERT INTO todos(user_id,title,due,priority,done,created,done_at) VALUES(?,?,?,?,?,?,?)",
                       (uid, title, iso(d), pr, done, iso(-3), iso(-1) if done else None))
        mats = db.execute("SELECT m.id,m.title,m.topic,cs.subject FROM materials m JOIN class_subjects cs ON cs.id=m.cs_id WHERE cs.class_id=1 AND m.approved=1 ORDER BY m.id").fetchall()
        for m in mats[:3]:
            db.execute("INSERT INTO library(user_id,kind,title,ref_id,tag,created,updated) VALUES(5,'material',?,?,?,?,?)", (m["title"], m["id"], m["subject"], iso(-5), iso(-5)))
        db.execute("INSERT INTO library(user_id,kind,title,content,tag,created,updated) VALUES(5,'note',?,?,?,?,?)",
                   ("Vieta cheat-sheet", "x1 + x2 = -b/a\nx1 * x2 = c/a\nCheck: plug the roots back in.", "Math", iso(-4), iso(-4)))
        db.execute("INSERT INTO library(user_id,kind,title,url,tag,created,updated) VALUES(5,'link',?,?,?,?,?)",
                   ("Khan Academy: quadratics", "https://www.khanacademy.org/math/algebra", "Math", iso(-6), iso(-6)))
    db.commit()


class ProfileIn(BaseModel):
    bio: str = ""
    phone: str = ""
    email: str = ""
    goal: str = ""
    interests: str = ""


class AvatarIn(BaseModel):
    data_url: str


class TodoIn(BaseModel):
    title: str
    due: str | None = None
    priority: str = "normal"


class TodoPatch(BaseModel):
    title: str | None = None
    due: str | None = None
    priority: str | None = None
    done: bool | None = None


class LibIn(BaseModel):
    kind: str
    title: str
    content: str | None = None
    url: str | None = None
    ref_id: int | None = None
    tag: str = ""


def make_router(DB, me, now, iso):
    r = APIRouter()
    rows = lambda q, *a: [dict(x) for x in DB.execute(q, a).fetchall()]

    def my_cs(u):
        if u["role"] == "student":
            return rows("""SELECT cs.id, cs.subject, c.name class_name, u.name teacher, cs.teacher_id FROM class_subjects cs JOIN classes c ON c.id=cs.class_id
                           JOIN enrollments e ON e.class_id=c.id JOIN users u ON u.id=cs.teacher_id WHERE e.student_id=?""", u["id"])
        if u["role"] == "teacher":
            return rows("SELECT cs.id, cs.subject, c.name class_name, cs.class_id FROM class_subjects cs JOIN classes c ON c.id=cs.class_id WHERE cs.teacher_id=?", u["id"])
        return []

    def prof(uid):
        p = DB.execute("SELECT * FROM profiles WHERE user_id=?", (uid,)).fetchone()
        if not p:
            DB.execute("INSERT INTO profiles(user_id,joined) VALUES(?,?)", (uid, iso(now())))
            p = DB.execute("SELECT * FROM profiles WHERE user_id=?", (uid,)).fetchone()
        d = dict(p)
        d["custom_avatar"] = bool(d.pop("avatar"))
        return d

    # ------------------------------------------------------------ avatar
    @r.get("/api/avatar/{uid}")
    def avatar(uid: int):
        p = DB.execute("SELECT avatar FROM profiles WHERE user_id=?", (uid,)).fetchone()
        if p and p["avatar"]:
            m = re.match(r"data:(image/(?:png|jpeg|webp));base64,(.+)$", p["avatar"], re.S)
            if m:
                return Response(base64.b64decode(m.group(2)), media_type=m.group(1), headers={"Cache-Control": "no-cache"})
        f = os.path.join(FRONT, "avatars", f"u{uid}.svg")
        if not os.path.exists(f):
            raise HTTPException(404, "no avatar")
        return FileResponse(f, headers={"Cache-Control": "no-cache"})

    @r.post("/api/profile/avatar")
    def set_avatar(b: AvatarIn, u=Depends(me)):
        if not re.match(r"data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$", b.data_url) or len(b.data_url) > MAX_AVATAR:
            raise HTTPException(400, "Use a PNG, JPEG or WEBP image under ~400 KB")
        prof(u["id"])
        DB.execute("UPDATE profiles SET avatar=? WHERE user_id=?", (b.data_url, u["id"]))
        DB.commit()
        return {"ok": True}

    @r.delete("/api/profile/avatar")
    def reset_avatar(u=Depends(me)):
        prof(u["id"])
        DB.execute("UPDATE profiles SET avatar=NULL WHERE user_id=?", (u["id"],))
        DB.commit()
        return {"ok": True}

    # ------------------------------------------------------------ profile + summary + badges
    def student_summary(u):
        sid, subs, badges = u["id"], [], []
        best = None
        for cs in my_cs(u):
            rk_rows = rk.class_ranking(DB, cs["id"])
            mine = next((x for x in rk_rows if x["student_id"] == sid), None)
            prev = next((x for x in rk.class_ranking(DB, cs["id"], as_of=iso(now() - timedelta(days=7))) if x["student_id"] == sid), None)
            rank = mine["rank"] if mine else None
            moved = (prev["rank"] - rank) if (prev and prev["overall"] is not None and rank) else 0
            subs.append({"cs_id": cs["id"], "subject": cs["subject"], "class_name": cs["class_name"], "teacher": cs["teacher"], "teacher_id": cs["teacher_id"],
                         "overall": mine["overall"] if mine else None, "rank": rank, "class_size": len(rk_rows), "moved": moved})
            if rank and (best is None or rank < best["rank"]):
                best = {"rank": rank, "subject": cs["subject"]}
        tests = DB.execute("SELECT COUNT(*) n, MAX(score_pct) mx, AVG(score_pct) av FROM attempts WHERE student_id=?", (sid,)).fetchone()
        asked = DB.execute("SELECT COUNT(*) FROM tutor_messages WHERE student_id=? AND role='student'", (sid,)).fetchone()[0]
        since = iso(now() - timedelta(days=7))
        days = set()
        for q in ("SELECT created d FROM tutor_messages WHERE student_id=? AND role='student' AND created>=?", "SELECT submitted_at d FROM attempts WHERE student_id=? AND submitted_at>=?"):
            days |= {x["d"][:10] for x in DB.execute(q, (sid, since)).fetchall()}
        streak = 0
        d = now().date()
        alld = {x["d"][:10] for x in DB.execute("SELECT created d FROM tutor_messages WHERE student_id=? UNION SELECT submitted_at FROM attempts WHERE student_id=?", (sid, sid)).fetchall()}
        while d.isoformat() in alld:
            streak += 1
            d -= timedelta(days=1)
        badges = [
            {"id": "first", "title": "First test", "desc": "Completed your first test", "earned": tests["n"] >= 1},
            {"id": "perfect", "title": "Perfect score", "desc": "Scored 100% on a test", "earned": (tests["mx"] or 0) >= 99.9},
            {"id": "top3", "title": "Top 3", "desc": "Reached the top 3 in a subject", "earned": bool(best and best["rank"] <= 3)},
            {"id": "curious", "title": "Curious mind", "desc": "Asked the AI tutor 10+ questions", "earned": asked >= 10},
            {"id": "active", "title": "Active week", "desc": "Learned on 5+ different days in the last 7", "earned": len(days) >= 5},
            {"id": "climber", "title": "Climber", "desc": "Moved up in a class ranking this week", "earned": any(s["moved"] > 0 for s in subs)},
        ]
        return {"subjects": subs, "stats": [["Tests taken", tests["n"]], ["Average test score", round(tests["av"]) if tests["av"] is not None else None], ["Tutor questions", asked], ["Day streak", streak]], "badges": badges}

    def teacher_summary(u):
        tid, classes, students = u["id"], [], 0
        pend_mat = DB.execute("SELECT COUNT(*) FROM materials m JOIN class_subjects cs ON cs.id=m.cs_id WHERE cs.teacher_id=? AND m.approved=0", (tid,)).fetchone()[0]
        for cs in my_cs(u):
            rr = rk.class_ranking(DB, cs["id"])
            vals = [x["overall"] for x in rr if x["overall"] is not None]
            classes.append({"cs_id": cs["id"], "subject": cs["subject"], "class_name": cs["class_name"], "students": len(rr), "avg": round(sum(vals) / len(vals), 1) if vals else None})
            students += len(rr)
        tests = DB.execute("SELECT COUNT(*) FROM tests t JOIN class_subjects cs ON cs.id=t.cs_id WHERE cs.teacher_id=? AND t.kind='official'", (tid,)).fetchone()[0]
        mats = DB.execute("SELECT COUNT(*) FROM materials m JOIN class_subjects cs ON cs.id=m.cs_id WHERE cs.teacher_id=?", (tid,)).fetchone()[0]
        pend = DB.execute("""SELECT COUNT(*) FROM attempt_answers a JOIN attempts at ON at.id=a.attempt_id JOIN tests t ON t.id=at.test_id JOIN class_subjects cs ON cs.id=t.cs_id
                             WHERE cs.teacher_id=? AND a.status IN ('flagged','challenged')""", (tid,)).fetchone()[0]
        badges = [
            {"id": "author", "title": "Material author", "desc": "Published 3+ learning materials", "earned": mats >= 3},
            {"id": "builder", "title": "Test builder", "desc": "Created 2+ official tests", "earned": tests >= 2},
            {"id": "inbox", "title": "Review inbox zero", "desc": "No grades waiting for review", "earned": pend == 0},
            {"id": "mentor", "title": "Mentor", "desc": "Teaching 10+ students", "earned": students >= 10},
            {"id": "multi", "title": "Multi-class", "desc": "Teaching 2+ classes", "earned": len(classes) >= 2},
        ]
        return {"classes": classes, "stats": [["Students", students], ["Materials", mats], ["Official tests", tests], ["Awaiting review", pend + pend_mat]], "badges": badges}

    @r.get("/api/profile")
    def get_profile(u=Depends(me)):
        out = {"user": u, "profile": prof(u["id"])}
        out.update(student_summary(u) if u["role"] == "student" else teacher_summary(u) if u["role"] == "teacher" else {"stats": [], "badges": [], "subjects": [], "classes": []})
        if u["role"] == "parent":
            out["children"] = rows("SELECT u.id, u.name FROM parent_links pl JOIN users u ON u.id=pl.student_id WHERE pl.parent_id=?", u["id"])
        DB.commit()
        return out

    @r.put("/api/profile")
    def put_profile(b: ProfileIn, u=Depends(me)):
        if len(b.bio) > 400 or len(b.goal) > 160 or len(b.interests) > 160:
            raise HTTPException(400, "Text too long")
        if b.email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", b.email):
            raise HTTPException(400, "Invalid email")
        prof(u["id"])
        DB.execute("UPDATE profiles SET bio=?,phone=?,email=?,goal=?,interests=? WHERE user_id=?", (b.bio.strip(), b.phone.strip()[:30], b.email.strip(), b.goal.strip(), b.interests.strip(), u["id"]))
        DB.commit()
        return {"ok": True}

    # ------------------------------------------------------------ to-do
    def school_items(u):
        out, n = [], now()
        if u["role"] == "student":
            sid = u["id"]
            for cs in my_cs(u):
                for t in rows("SELECT * FROM tests WHERE cs_id=? AND kind='official' AND status='published'", cs["id"]):
                    used = DB.execute("SELECT COUNT(*) FROM attempts WHERE test_id=? AND student_id=?", (t["id"], sid)).fetchone()[0]
                    if used < t["max_attempts"] and datetime.fromisoformat(t["opens"]) <= n <= datetime.fromisoformat(t["due"]):
                        out.append({"kind": "test", "title": f"{cs['subject']}: {t['title']}", "due": t["due"], "link": f"#/test/{t['id']}"})
                for a in rows("SELECT * FROM assignments WHERE cs_id=?", cs["id"]):
                    if not DB.execute("SELECT 1 FROM submissions WHERE assignment_id=? AND student_id=?", (a["id"], sid)).fetchone() and datetime.fromisoformat(a["due"]) >= n - timedelta(days=3):
                        out.append({"kind": "assignment", "title": f"{cs['subject']}: {a['title']}", "due": a["due"], "link": f"#/subject/{cs['id']}"})
        elif u["role"] == "teacher":
            pend = DB.execute("""SELECT COUNT(*) FROM attempt_answers a JOIN attempts at ON at.id=a.attempt_id JOIN tests t ON t.id=at.test_id JOIN class_subjects cs ON cs.id=t.cs_id
                                 WHERE cs.teacher_id=? AND a.status IN ('flagged','challenged')""", (u["id"],)).fetchone()[0]
            if pend:
                out.append({"kind": "review", "title": f"{pend} written answer(s) waiting for your review", "due": None, "link": "#/t/review"})
            al = sum(len(rk.alerts_for(DB, cs["id"])) for cs in my_cs(u))
            if al:
                out.append({"kind": "alert", "title": f"{al} student(s) need intervention", "due": None, "link": "#/t/alerts"})
            pm = DB.execute("SELECT COUNT(*) FROM materials m JOIN class_subjects cs ON cs.id=m.cs_id WHERE cs.teacher_id=? AND m.approved=0", (u["id"],)).fetchone()[0]
            if pm:
                out.append({"kind": "material", "title": f"{pm} new material version(s) to approve", "due": None, "link": "#/t"})
        return sorted(out, key=lambda x: x["due"] or "0")

    @r.get("/api/todos")
    def todos(u=Depends(me)):
        mine = rows("SELECT * FROM todos WHERE user_id=? ORDER BY done, COALESCE(due,'9'), id", u["id"])
        return {"mine": [{**t, "done": bool(t["done"])} for t in mine], "school": school_items(u)}

    @r.post("/api/todos")
    def add_todo(b: TodoIn, u=Depends(me)):
        title = b.title.strip()
        if not title or len(title) > 160:
            raise HTTPException(400, "Title required (max 160 characters)")
        if b.priority not in ("low", "normal", "high"):
            raise HTTPException(400, "bad priority")
        if b.due:
            try:
                datetime.fromisoformat(b.due)
            except ValueError:
                raise HTTPException(400, "bad due date")
        i = DB.execute("INSERT INTO todos(user_id,title,due,priority,created) VALUES(?,?,?,?,?)", (u["id"], title, b.due or None, b.priority, iso(now()))).lastrowid
        DB.commit()
        return {"id": i}

    def own(table, i, u):
        row = DB.execute(f"SELECT * FROM {table} WHERE id=? AND user_id=?", (i, u["id"])).fetchone()
        if not row:
            raise HTTPException(404, "not found")
        return dict(row)

    @r.patch("/api/todos/{i}")
    def patch_todo(i: int, b: TodoPatch, u=Depends(me)):
        t = own("todos", i, u)
        title = b.title.strip() if b.title is not None else t["title"]
        if not title:
            raise HTTPException(400, "Title required")
        done = t["done"] if b.done is None else int(b.done)
        DB.execute("UPDATE todos SET title=?,due=?,priority=?,done=?,done_at=? WHERE id=?",
                   (title, b.due if b.due is not None else t["due"], b.priority or t["priority"], done, iso(now()) if done and not t["done"] else (t["done_at"] if done else None), i))
        DB.commit()
        return {"ok": True}

    @r.delete("/api/todos/{i}")
    def del_todo(i: int, u=Depends(me)):
        own("todos", i, u)
        DB.execute("DELETE FROM todos WHERE id=?", (i,))
        DB.commit()
        return {"ok": True}

    # ------------------------------------------------------------ library
    def can_see_material(u, m):
        cs = [c["id"] for c in my_cs(u)]
        if m["cs_id"] not in cs:
            return False
        return u["role"] == "teacher" or bool(m["approved"])

    @r.get("/api/library")
    def library(u=Depends(me)):
        out = []
        for it in rows("SELECT * FROM library WHERE user_id=? ORDER BY updated DESC, id DESC", u["id"]):
            if it["kind"] == "material":
                m = DB.execute("SELECT m.*, cs.subject FROM materials m JOIN class_subjects cs ON cs.id=m.cs_id WHERE m.id=?", (it["ref_id"],)).fetchone()
                if not m or not can_see_material(u, dict(m)):
                    it["content"], it["missing"] = None, True
                else:
                    it.update(content=m["content"], topic=m["topic"], subject=m["subject"], version=m["version"])
            out.append(it)
        return out

    @r.get("/api/library/available")
    def available(u=Depends(me)):
        ids = {x["ref_id"] for x in rows("SELECT ref_id FROM library WHERE user_id=? AND kind='material'", u["id"])}
        res = []
        for cs in my_cs(u):
            for m in rows("SELECT id,title,topic,version,approved FROM materials WHERE cs_id=? ORDER BY topic,id", cs["id"]):
                if m["id"] not in ids and (u["role"] == "teacher" or m["approved"]):
                    res.append({**m, "subject": cs["subject"], "class_name": cs["class_name"]})
        return res

    @r.post("/api/library")
    def add_lib(b: LibIn, u=Depends(me)):
        if b.kind not in KINDS or not b.title.strip() or len(b.title) > 120:
            raise HTTPException(400, "bad item")
        if b.kind == "material":
            m = DB.execute("SELECT * FROM materials WHERE id=?", (b.ref_id,)).fetchone()
            if not m or not can_see_material(u, dict(m)):
                raise HTTPException(403, "material not available to you")
        if b.kind == "link" and not re.match(r"^https?://", (b.url or "")):
            raise HTTPException(400, "Links must start with http:// or https://")
        if b.kind == "note" and len(b.content or "") > 5000:
            raise HTTPException(400, "Note too long")
        t = iso(now())
        i = DB.execute("INSERT INTO library(user_id,kind,title,content,url,ref_id,tag,created,updated) VALUES(?,?,?,?,?,?,?,?,?)",
                       (u["id"], b.kind, b.title.strip(), b.content if b.kind == "note" else None, b.url if b.kind == "link" else None, b.ref_id if b.kind == "material" else None, b.tag.strip()[:30], t, t)).lastrowid
        DB.commit()
        return {"id": i}

    @r.put("/api/library/{i}")
    def upd_lib(i: int, b: LibIn, u=Depends(me)):
        it = own("library", i, u)
        if it["kind"] == "note":
            DB.execute("UPDATE library SET title=?,content=?,tag=?,updated=? WHERE id=?", (b.title.strip(), (b.content or "")[:5000], b.tag.strip()[:30], iso(now()), i))
        else:
            DB.execute("UPDATE library SET title=?,tag=?,updated=? WHERE id=?", (b.title.strip(), b.tag.strip()[:30], iso(now()), i))
        DB.commit()
        return {"ok": True}

    @r.delete("/api/library/{i}")
    def del_lib(i: int, u=Depends(me)):
        own("library", i, u)
        DB.execute("DELETE FROM library WHERE id=?", (i,))
        DB.commit()
        return {"ok": True}

    return r
