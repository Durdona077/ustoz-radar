"""Unit tests for the agreed ranking rules. Run: cd ustoz-radar && python -m pytest -q"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
import pytest
import db as dbm, ranking as rk

@pytest.fixture(scope="module")
def DB():
    return dbm.init_if_empty()

def test_weights_sum_to_one():
    assert abs(sum(rk.WEIGHTS.values()) - 1) < 1e-9 and abs(sum(rk.UWEIGHTS.values()) - 1) < 1e-9

def test_blend_renormalises_missing():
    assert rk.blend({"a": 100, "b": None}, {"a": .4, "b": .6}) == 100
    assert rk.blend({"a": None}, {"a": 1}) is None

def test_difficulty_weighted_tests():
    tl = [{"kind": "official", "difficulty": "easy", "score_pct": 100}, {"kind": "official", "difficulty": "hard", "score_pct": 0}]
    assert rk.tests_score(tl) == 25            # (100*1 + 0*3) / 4

def test_growth_percent_cap_and_zero_prev():
    g = lambda *s: rk.growth([{"kind": "official", "score_pct": x} for x in s])
    assert g(50, 60)[0] == 20.0
    assert g(10, 90)[0] == 100.0               # capped at +100%
    assert g(80)[0] is None                    # one result -> no growth
    tl = [{"kind": "baseline", "score_pct": 40}, {"kind": "official", "score_pct": 0}, {"kind": "official", "score_pct": 60}]
    assert rk.growth(tl)[0] == 50.0            # previous 0 -> baseline 40 -> +50%

def test_late_penalty_and_excuse(DB):
    # 80 pts, 2 calendar days late -> 64 ; floor at zero ; excused waives
    DB.execute("INSERT INTO assignments(id,cs_id,title,max_score,due) VALUES(900,1,'x',100,'2026-01-01T00:00:00')")
    DB.execute("INSERT INTO submissions(assignment_id,student_id,score,submitted_at,excused) VALUES(900,5,80,'2026-01-02T12:00:00',0)")  # 1.5d -> 2 days
    DB.execute("INSERT INTO submissions(assignment_id,student_id,score,submitted_at,excused) VALUES(900,6,80,'2026-01-20T00:00:00',0)")  # 19d -> floor 0
    DB.execute("INSERT INTO submissions(assignment_id,student_id,score,submitted_at,excused) VALUES(900,7,80,'2026-01-20T00:00:00',1)")  # excused
    def final(sid):
        return next(d for d in rk.assignments_score(DB, sid, 1)[1] if d["title"] == "x")["final"]
    assert final(5) == 64.0 and final(6) == 0 and final(7) == 80.0

def test_provisional_and_ranking_order(DB):
    p = rk.student_subject(DB, 5, 2)           # demo student has no assignments/observations in Physics
    assert p["provisional"] and "assignments" in p["missing"] and p["completeness"] < 100
    rows = rk.class_ranking(DB, 1)
    assert [r["rank"] for r in rows] == list(range(1, len(rows) + 1))
    assert all(rows[i]["overall"] >= rows[i + 1]["overall"] for i in range(len(rows) - 1))

def test_misconception_needs_repeat_evidence(DB):
    for m in rk.misconceptions(DB, 1):
        for s in m["students"]:
            if s["status"] == "confirmed":
                assert s["evidence"] >= 2 or s["failed_checks"] >= 1


# ---------------------------------------------------------------- weekly statistics / privacy
import json
from datetime import datetime, timedelta
import stats as wk

def test_as_of_time_travel_excludes_later_evidence(DB):
    now = datetime.utcnow()
    old = rk.student_subject(DB, 5, 1, as_of=(now - timedelta(days=30)).replace(microsecond=0).isoformat())
    cur = rk.student_subject(DB, 5, 1)
    assert len(old["history"]) < len(cur["history"])            # only the baseline existed 30 days ago
    assert all(h["at"] <= (now - timedelta(days=30)).isoformat() for h in old["history"])

def test_weekly_windows_do_not_overlap(DB):
    now = datetime.utcnow()
    t7, t14 = [(now - timedelta(days=d)).replace(microsecond=0).isoformat() for d in (7, 14)]
    end = (now + timedelta(seconds=1)).replace(microsecond=0).isoformat()
    this_w, last_w = wk.window(DB, [5], 1, t7, end), wk.window(DB, [5], 1, t14, t7)
    both = wk.window(DB, [5], 1, t14, end)
    assert this_w["events"] + last_w["events"] == both["events"]
    assert sum(b["this"] for b in wk._week_bars(wk.daily(DB, [5], 1, now), now)) <= this_w["events"] + 1

def test_student_stats_never_leak_other_students(DB):
    others = [r["name"] for r in rk.class_ranking(DB, 1) if r["student_id"] != 5]
    payload = json.dumps(wk.student_stats(DB, 5, 1, datetime.utcnow()))
    assert not any(n in payload for n in others)
    assert "student_id" not in payload.replace('"student_id": 5', "")

def test_class_average_hidden_for_small_groups(DB, monkeypatch):
    monkeypatch.setattr(wk, "MIN_GROUP", 99)
    s = wk.student_stats(DB, 5, 1, datetime.utcnow())
    assert s["show_class"] is False and all(t["class_avg"] is None for t in s["topics"]) and all(x["class_avg"] is None for x in s["timeline"])

def test_contributions_sum_to_overall(DB):
    s = wk.student_stats(DB, 5, 1, datetime.utcnow())
    assert abs(sum(c["points"] or 0 for c in s["contributions"]) - s["overall"]) < 0.6   # rounding of 5 parts
