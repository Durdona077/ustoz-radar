"""SQLite schema + deterministic demo seed."""
import json
import os
import random
import sqlite3
import threading
from datetime import datetime, timedelta

from bank import BANK, MATERIALS, MISC

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "ustoz.db"))

SCHEMA = """
CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, role TEXT, lang TEXT DEFAULT 'uz');
CREATE TABLE classes(id INTEGER PRIMARY KEY, name TEXT, grade INTEGER, year TEXT);
CREATE TABLE class_subjects(id INTEGER PRIMARY KEY, class_id INTEGER, subject TEXT, teacher_id INTEGER);
CREATE TABLE enrollments(student_id INTEGER, class_id INTEGER);
CREATE TABLE parent_links(parent_id INTEGER, student_id INTEGER, code TEXT);
CREATE TABLE materials(id INTEGER PRIMARY KEY, cs_id INTEGER, topic TEXT, title TEXT, content TEXT,
  version INTEGER DEFAULT 1, approved INTEGER DEFAULT 1, created TEXT);
CREATE TABLE tests(id INTEGER PRIMARY KEY, cs_id INTEGER, title TEXT, difficulty TEXT, kind TEXT DEFAULT 'official',
  status TEXT DEFAULT 'published', time_limit_min INTEGER, max_attempts INTEGER DEFAULT 1,
  opens TEXT, due TEXT, owner_student_id INTEGER, created TEXT);
CREATE TABLE questions(id INTEGER PRIMARY KEY, test_id INTEGER, qtype TEXT, topic TEXT, text TEXT,
  options TEXT, answer TEXT, points REAL DEFAULT 1, explanation TEXT, keywords TEXT, misconceptions TEXT);
CREATE TABLE attempts(id INTEGER PRIMARY KEY, test_id INTEGER, student_id INTEGER, score_pct REAL,
  submitted_at TEXT, attempt_no INTEGER DEFAULT 1);
CREATE TABLE attempt_answers(id INTEGER PRIMARY KEY, attempt_id INTEGER, question_id INTEGER, answer TEXT,
  correct REAL, ai_confidence REAL, flagged INTEGER DEFAULT 0, status TEXT DEFAULT 'auto', feedback TEXT);
CREATE TABLE drafts(test_id INTEGER, student_id INTEGER, answers TEXT, started_at TEXT, PRIMARY KEY(test_id, student_id));
CREATE TABLE extensions(test_id INTEGER, student_id INTEGER, until TEXT);
CREATE TABLE assignments(id INTEGER PRIMARY KEY, cs_id INTEGER, title TEXT, max_score REAL, due TEXT);
CREATE TABLE submissions(id INTEGER PRIMARY KEY, assignment_id INTEGER, student_id INTEGER, score REAL,
  submitted_at TEXT, excused INTEGER DEFAULT 0);
CREATE TABLE activities(id INTEGER PRIMARY KEY, cs_id INTEGER, title TEXT);
CREATE TABLE activity_completions(activity_id INTEGER, student_id INTEGER);
CREATE TABLE observations(id INTEGER PRIMARY KEY, student_id INTEGER, cs_id INTEGER, criterion TEXT, level INTEGER, created TEXT);
CREATE TABLE tutor_checks(id INTEGER PRIMARY KEY, student_id INTEGER, cs_id INTEGER, topic TEXT, passed INTEGER, created TEXT);
CREATE TABLE tutor_messages(id INTEGER PRIMARY KEY, student_id INTEGER, cs_id INTEGER, role TEXT, content TEXT, topic TEXT, created TEXT);
CREATE TABLE notifications(id INTEGER PRIMARY KEY, user_id INTEGER, text TEXT, created TEXT, read INTEGER DEFAULT 0);
CREATE TABLE interventions(id INTEGER PRIMARY KEY, student_id INTEGER, cs_id INTEGER, topic TEXT, test_id INTEGER, note TEXT, created TEXT);
"""


class _Result:
    """Fully-fetched result so no cursor is shared between threads."""
    def __init__(self, rows, lastrowid):
        self._rows, self._i, self.lastrowid = rows, 0, lastrowid
    def fetchall(self):
        return list(self._rows)
    def fetchone(self):
        return self._rows[0] if self._rows else None
    def __iter__(self):
        return iter(self._rows)


class SafeDB:
    """One sqlite connection serialised by a lock (FastAPI runs sync endpoints in a thread pool)."""
    def __init__(self, path):
        self._c = sqlite3.connect(path, check_same_thread=False)
        self._c.row_factory = sqlite3.Row
        self._lock = threading.RLock()
    def execute(self, q, params=()):
        with self._lock:
            cur = self._c.execute(q, params)
            return _Result(cur.fetchall() if cur.description else [], cur.lastrowid)
    def executescript(self, q):
        with self._lock:
            return self._c.executescript(q)
    def commit(self):
        with self._lock:
            self._c.commit()


def connect():
    return SafeDB(DB_PATH)


def iso(dt):
    return dt.replace(microsecond=0).isoformat()


def init_if_empty():
    fresh = not os.path.exists(DB_PATH)
    db = connect()
    if fresh or not db.execute("SELECT name FROM sqlite_master WHERE name='users'").fetchone():
        db.executescript(SCHEMA)
        seed(db)
        db.commit()
    return db


def add_questions(db, test_id, subject, topics, only_first=False, kinds=None):
    for topic in topics:
        items = BANK[subject][topic]
        if only_first:
            items = items[:1]
        for qt, text, opts, ans, pts, expl, kw in items:
            if kinds and qt not in kinds:
                continue
            db.execute("INSERT INTO questions(test_id,qtype,topic,text,options,answer,points,explanation,keywords,misconceptions) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (test_id, qt, topic, text, json.dumps(opts) if opts else None, ans, pts, expl, json.dumps(kw) if kw else None,
                        json.dumps(MISC[text]) if text in MISC else None))


def seed(db):
    rnd = random.Random(42)
    now = datetime.utcnow()
    year = "2026-2027"
    db.execute("INSERT INTO classes VALUES(1,'9-A',9,?)", (year,))
    db.execute("INSERT INTO classes VALUES(2,'9-B',9,?)", (year,))

    users = [
        (1, "Ulugbek Sharipov", "admin"), (2, "Dilnoza Karimova", "teacher"), (3, "Bobur Aliyev", "teacher"),
        (4, "Rahima Rakhimova", "parent"), (20, "Gulchehra Yuldasheva", "teacher"),
    ]
    stu_a = ["Aziz Rakhimov", "Madina Yusupova", "Jasur Tursunov", "Sevara Nazarova", "Otabek Ismoilov",
             "Malika Abdullaeva", "Sardor Khamidov", "Nigora Saidova"]
    stu_b = ["Timur Karimov", "Zarina Ergasheva", "Dilshod Rustamov", "Gulnora Sobirova", "Shahzod Bekmurodov", "Kamola Umarova"]
    sid = 5
    student_class = {}
    for n in stu_a:
        users.append((sid, n, "student")); student_class[sid] = 1; sid += 1
    for n in stu_b:
        users.append((sid, n, "student")); student_class[sid] = 2; sid += 1
    for u in users:
        db.execute("INSERT INTO users(id,name,role,lang) VALUES(?,?,?,?)", (*u, "uz"))
    for s, c in student_class.items():
        db.execute("INSERT INTO enrollments VALUES(?,?)", (s, c))
    db.execute("INSERT INTO parent_links VALUES(4,5,'PAR-AZ7K2')")
    db.execute("INSERT INTO notifications(user_id,text,created) VALUES(4,'Welcome! Your child Aziz is linked.',?)", (iso(now),))

    css = [(1, 1, "Math", 2), (2, 1, "Physics", 3), (3, 2, "Math", 2), (4, 2, "Physics", 3), (5, 1, "Biology", 20), (6, 2, "Biology", 20)]
    for c in css:
        db.execute("INSERT INTO class_subjects VALUES(?,?,?,?)", c)
        for topic, content in MATERIALS[c[2]].items():
            db.execute("INSERT INTO materials(cs_id,topic,title,content,created) VALUES(?,?,?,?,?)",
                       (c[0], topic, topic, content, iso(now - timedelta(days=45))))

    ability_base = {s: rnd.uniform(0.55, 0.93) for s in student_class}
    ability_base[5] = 0.62       # Aziz (demo student)
    ability_base[6] = 0.95       # Madina (top)
    trend = {s: rnd.uniform(0.0, 0.12) for s in student_class}
    trend[7] = -0.22        # Jasur: declining
    topics_of = {k: list(v) for k, v in MATERIALS.items()}

    def make_attempt(test_id, s, when, p_fn, subject):
        qs = db.execute("SELECT * FROM questions WHERE test_id=?", (test_id,)).fetchall()
        cur = db.execute("INSERT INTO attempts(test_id,student_id,score_pct,submitted_at) VALUES(?,?,0,?)", (test_id, s, iso(when)))
        aid = cur.lastrowid
        got = tot = 0
        for q in qs:
            p = p_fn(q["topic"])
            ok = 1.0 if rnd.random() < p else 0.0
            conf, flagged, status = None, 0, "auto"
            if q["qtype"] == "written":
                ok = round(rnd.choice([1.0, 0.67, 0.33, 0.0]) if p < 0.9 else 1.0, 2)
                conf = round(rnd.uniform(0.5, 0.95), 2)
                flagged = 1 if conf < 0.7 else 0
                status = "flagged" if flagged else "auto"
            chosen = "(seed)"
            if q["qtype"] in ("mcq", "tf"):
                opts = json.loads(q["options"])
                if ok:
                    chosen = q["answer"]
                else:
                    wrong = [o for o in opts if o != q["answer"]]
                    tagged = [o for o in (json.loads(q["misconceptions"]).keys() if q["misconceptions"] else []) if o in wrong]
                    pool = tagged if (tagged and rnd.random() < 0.8) else wrong
                    chosen = pool[int(len(pool) * rnd.random() ** 2)]      # skewed: first tagged option dominates
            db.execute("INSERT INTO attempt_answers(attempt_id,question_id,answer,correct,ai_confidence,flagged,status) VALUES(?,?,?,?,?,?,?)",
                       (aid, q["id"], chosen, ok, conf, flagged, status))
            got += ok * q["points"]; tot += q["points"]
        db.execute("UPDATE attempts SET score_pct=? WHERE id=?", (round(100 * got / tot, 1), aid))

    for cs_id, class_id, subject, teacher in css:
        tps = topics_of[subject]
        ability = {k: (min(0.97, v + 0.30) if (k == 5 and subject == "Biology") else v) for k, v in ability_base.items()}   # Aziz: strong in Biology
        # baseline
        db.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cs_id, f"{subject} baseline", "easy", "baseline", "published", 15, 1, iso(now - timedelta(days=41)), iso(now - timedelta(days=39)), iso(now - timedelta(days=42))))
        b = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        add_questions(db, b, subject, tps, only_first=True)
        # T1 easy: topics 1-2 (objective), T2 hard: topics 3-4 (+written)
        db.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cs_id, f"{subject} Test 1", "easy", "official", "published", 20, 1, iso(now - timedelta(days=22)), iso(now - timedelta(days=18)), iso(now - timedelta(days=23))))
        t1 = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        add_questions(db, t1, subject, tps[:2])
        db.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cs_id, f"{subject} Test 2", "hard", "official", "published", 25, 1, iso(now - timedelta(days=9)), iso(now - timedelta(days=5)), iso(now - timedelta(days=10))))
        t2 = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        add_questions(db, t2, subject, tps[2:])

        # Test 3: OPEN right now, nobody has taken it -> the live demo path (student takes it, teacher sees the update)
        db.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cs_id, f"{subject} Test 3", "medium", "official", "published", 25, 1, iso(now - timedelta(hours=1)), iso(now + timedelta(days=3)), iso(now - timedelta(hours=2))))
        t3 = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        add_questions(db, t3, subject, tps)

        students = [s for s, c in student_class.items() if c == class_id]
        for s in students:
            a, tr = ability[s], trend[s]
            weak = (s == 5 and subject == "Math")

            def pfn(topic, a=a, tr=tr, weak=weak, scale=1.0):
                if weak and topic == "Vieta's theorem":
                    return 0.0
                return max(0.05, min(0.98, a + scale))

            make_attempt(b, s, now - timedelta(days=40), lambda t, pf=pfn: pf(t, scale=-0.15), subject)
            make_attempt(t1, s, now - timedelta(days=19), lambda t, pf=pfn: pf(t, scale=0.0), subject)
            make_attempt(t2, s, now - timedelta(days=6), lambda t, pf=pfn, tr=tr: pf(t, scale=tr if tr < 0 else tr - 0.08), subject)

        # weekly practice quizzes (archived = hidden from lists; they feed topic mastery + weekly stats, never the ranking)
        for days_ago, label in ((12, "A"), (3, "B")):
            db.execute("INSERT INTO tests(cs_id,title,difficulty,kind,status,time_limit_min,max_attempts,opens,due,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (cs_id, f"{subject} weekly practice {label}", "easy", "practice", "archived", 10, 1, iso(now - timedelta(days=days_ago + 1)), iso(now - timedelta(days=days_ago)), iso(now - timedelta(days=days_ago + 1))))
            pt = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            add_questions(db, pt, subject, tps)
            for s_ in students:
                if rnd.random() < 0.85:
                    shift = (trend[s_] if days_ago < 7 else 0.0) + (0.12 if (s_ == 5 and days_ago < 7 and subject == "Math") else 0.0)
                    weak_ = (s_ == 5 and subject == "Math")
                    make_attempt(pt, s_, now - timedelta(days=days_ago, hours=rnd.randint(0, 20)),
                                 lambda t, a_=ability[s_], sh=shift, w=weak_: 0.0 if (w and t == "Vieta's theorem" and sh < 0.1) else max(0.05, min(0.98, a_ + sh)), subject)
        # AI tutor usage over the last 14 days; engagement shifts between weeks per student (Aziz ramps up = the demo story)
        for s_ in students:
            for d in range(14):
                this_week = d < 7
                mult = (1.9 if this_week else 0.5) if s_ == 5 else (1.0 + trend[s_] * 4 if this_week else 1.0)
                n = int(max(0, rnd.random() * 2.2 * ability[s_] * max(0.2, mult) + 0.35))
                for _ in range(n):
                    tp = rnd.choice(tps)
                    ts = iso(now - timedelta(days=d, hours=rnd.randint(0, 20), minutes=rnd.randint(0, 59)))
                    db.execute("INSERT INTO tutor_messages(student_id,cs_id,role,content,topic,created) VALUES(?,?,?,?,?,?)", (s_, cs_id, "student", f"Question about {tp}", tp, ts))
                    db.execute("INSERT INTO tutor_messages(student_id,cs_id,role,content,topic,created) VALUES(?,?,?,?,?,?)", (s_, cs_id, "tutor", f"Hint about {tp}", tp, ts))
        # assignments
        for k, (title, d) in enumerate([("Homework 1", 15), ("Homework 2", 5)]):
            db.execute("INSERT INTO assignments(cs_id,title,max_score,due) VALUES(?,?,100,?)", (cs_id, f"{subject} {title}", iso(now - timedelta(days=d))))
            aid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            for s in students:
                if s == 5 and subject == "Physics":
                    continue                      # Aziz: no assignment evidence in Physics -> provisional ranking
                if rnd.random() < 0.12:
                    continue
                late = rnd.random() < 0.25
                due = now - timedelta(days=d)
                when = due + timedelta(hours=rnd.randint(20, 70)) if late else due - timedelta(hours=rnd.randint(2, 40))
                db.execute("INSERT INTO submissions(assignment_id,student_id,score,submitted_at) VALUES(?,?,?,?)",
                           (aid, s, round(max(30, min(100, ability[s] * 100 + rnd.randint(-8, 8))), 0), iso(when)))
        # activities
        for i in range(6):
            db.execute("INSERT INTO activities(cs_id,title) VALUES(?,?)", (cs_id, f"{subject} exercise set {i + 1}"))
            aid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            for s in students:
                if rnd.random() < ability[s] + 0.1:
                    db.execute("INSERT INTO activity_completions VALUES(?,?)", (aid, s))
        # observations (rubric 1-4) and tutor checks
        for s in students:
            if not (s == 5 and subject == "Physics"):
                lvl = max(1, min(4, round(ability[s] * 4 + rnd.uniform(-0.6, 0.6))))
                db.execute("INSERT INTO observations(student_id,cs_id,criterion,level,created) VALUES(?,?,?,?,?)",
                           (s, cs_id, "Reasoning", lvl, iso(now - timedelta(days=8))))
            for _ in range(rnd.randint(2, 4)):
                tp = rnd.choice(tps)
                ok = 0 if (s == 5 and subject == "Math" and tp == "Vieta's theorem") else int(rnd.random() < ability[s] + 0.1)
                db.execute("INSERT INTO tutor_checks(student_id,cs_id,topic,passed,created) VALUES(?,?,?,?,?)", (s, cs_id, tp, ok, iso(now - timedelta(days=rnd.randint(1, 20)))))
        if subject == "Math" and class_id == 1:  # guarantee a confirmed misconception evidence for the demo student
            for _ in range(2):
                db.execute("INSERT INTO tutor_checks(student_id,cs_id,topic,passed,created) VALUES(5,?,?,0,?)", (cs_id, "Vieta's theorem", iso(now - timedelta(days=2))))
