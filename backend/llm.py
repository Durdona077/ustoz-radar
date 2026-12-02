"""LLM layer. Uses Gemini (free tier) when GEMINI_API_KEY is set; otherwise (or on any error) falls back to a
deterministic MOCK so the demo never breaks. Every function returns the same shape in both modes."""
import json
import os
import re

import httpx

from bank import BANK, MISC

KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
LANG_NAME = {"uz": "Uzbek (Latin script)", "ru": "Russian", "en": "English"}
STOP = set("the a an of is are to in and or for on with what why how do does it this that be as by at from i you me my we can".split())


def mode():
    return "gemini" if KEY else "mock"


def _call(prompt, system=None, json_mode=False):
    if not KEY:
        return None
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if json_mode:
        body["generationConfig"] = {"responseMimeType": "application/json"}
    try:
        r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                       headers={"x-goog-api-key": KEY}, json=body, timeout=30)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:  # rate limit, network, etc -> caller falls back to mock
        print("LLM error, falling back to mock:", e)
        return None


def _json(text):
    if not text:
        return None
    try:
        return json.loads(re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip())
    except Exception:
        return None


def _tokens(s):
    return {w for w in re.findall(r"[a-zA-Z0-9Ѐ-ӿ']+", s.lower()) if w not in STOP and len(w) > 2}


# ---------------------------------------------------------------- Socratic tutor
T = {  # mock phrasing per language
    "uz": {"ground": "O'qituvchi materialiga ko'ra: ", "q": "Sen o'zing fikrlab ko'r: ", "gen": "Bu mavzu o'qituvchi materialida yo'q. Umumiy bilim asosida: ",
           "hint": "Keling, birga o'ylaymiz."},
    "ru": {"ground": "По материалам учителя: ", "q": "Попробуй подумать сам: ", "gen": "Этого нет в материалах учителя. Общее объяснение: ",
           "hint": "Давай подумаем вместе."},
    "en": {"ground": "From your teacher's material: ", "q": "Try reasoning it out: ", "gen": "This is not in your teacher's material. General explanation: ",
           "hint": "Let's think it through together."},
}


def tutor(message, lang, materials, history):
    """materials: list of dicts(topic, content). Returns {reply, source: material|general, topic, check: {topic,question}|None}"""
    sysmsg = (f"You are Ustoz Radar, a Socratic school tutor. Reply in {LANG_NAME.get(lang, 'English')}. Prioritise the teacher's materials below; "
              "if they do not cover the question, you may use general knowledge but say so explicitly. Do NOT give the final answer immediately: "
              "ask one guiding question, give a small hint. Keep it under 90 words. Return JSON: "
              '{"reply": str, "source": "material"|"general", "topic": str|null, "check_question": str|null}.\n\nMATERIALS:\n'
              + "\n".join(f"[{m['topic']}] {m['content']}" for m in materials))
    hist = "\n".join(f"{h['role']}: {h['content']}" for h in history[-6:])
    data = _json(_call(f"{hist}\nstudent: {message}", system=sysmsg, json_mode=True))
    if data and data.get("reply"):
        t = data.get("topic")
        return {"reply": data["reply"], "source": data.get("source", "material"), "topic": t,
                "check": {"topic": t, "question": data["check_question"]} if data.get("check_question") and t else None}
    # ---- mock
    tr = T.get(lang, T["en"])
    mt = _tokens(message)
    best, score = None, 0
    for m in materials:
        sc = len(mt & _tokens(m["topic"] + " " + m["content"]))
        if sc > score:
            best, score = m, sc
    if best and score >= 1:
        first = best["content"].split(". ")[0].rstrip(".")
        guide = {"uz": f"{tr['ground']}{first}. {tr['q']}shu qoida sening misolingga qanday qo'llanadi?",
                 "ru": f"{tr['ground']}{first}. {tr['q']}как это правило применить к твоему примеру?",
                 "en": f"{tr['ground']}{first}. {tr['q']}how does this rule apply to your example?"}[lang if lang in T else "en"]
        return {"reply": f"{tr['hint']} {guide}", "source": "material", "topic": best["topic"],
                "check": {"topic": best["topic"], "question": f"In your own words: what is the key idea of '{best['topic']}'?"}}
    return {"reply": f"{tr['gen']}{tr['q']}what do you already know about this? {tr['hint']}", "source": "general", "topic": None, "check": None}


def judge_check(topic, question, answer, material):
    data = _json(_call(f"Topic: {topic}\nMaterial: {material}\nQuestion: {question}\nStudent answer: {answer}\n"
                       'Did the student show real understanding? Return JSON {"passed": bool, "feedback": str}', json_mode=True))
    if data and "passed" in data:
        return {"passed": bool(data["passed"]), "feedback": data.get("feedback", "")}
    ok = len(_tokens(answer) & _tokens(material)) >= 2
    return {"passed": ok, "feedback": "Good - that matches the material." if ok else "Not quite yet. Re-read the lesson and try once more."}


# ---------------------------------------------------------------- test drafting
def suggest_difficulty(questions):
    w = sum(1 for q in questions if q["qtype"] == "written")
    return "hard" if questions and w / len(questions) > 0.3 else "medium" if w else "easy"


def generate_test(subject, topics, n, materials, lang="en"):
    text = "\n".join(f"[{m['topic']}] {m['content']}" for m in materials if m["topic"] in topics)
    data = _json(_call(
        f"Create {n} school test questions in {LANG_NAME.get(lang, 'English')} from ONLY this material, covering topics {topics}. Mix mcq, tf, fill, written.\n{text}\n"
        'Return JSON list: [{"qtype":"mcq|tf|fill|written","topic":str,"text":str,"options":[str]|null,"answer":str,"points":number,"explanation":str,"keywords":[str]|null,"misconceptions":{"<wrong option>":"<short misconception label>"}|null}]',
        json_mode=True))
    if isinstance(data, list) and data:
        return data[:n], "gemini"
    pool = []
    for t in topics:
        for qt, text_, opts, ans, pts, expl, kw in BANK.get(subject, {}).get(t, []):
            pool.append({"qtype": qt, "topic": t, "text": text_, "options": opts, "answer": ans, "points": pts, "explanation": expl, "keywords": kw, "misconceptions": MISC.get(text_)})
    # round-robin across topics so each selected topic is represented
    by = {t: [q for q in pool if q["topic"] == t] for t in topics}
    out, i = [], 0
    while len(out) < n and any(by.values()):
        for t in topics:
            if by[t] and len(out) < n:
                out.append(by[t].pop(0))
    return out, "mock"


# ---------------------------------------------------------------- written answer grading
def grade_written(question, reference, keywords, answer):
    """Returns {score: 0..1, confidence: 0..1, feedback}. Low confidence -> flagged for teacher review."""
    data = _json(_call(f"Question: {question}\nReference answer: {reference}\nStudent answer: {answer}\n"
                       'Grade 0..1 (partial credit allowed). Return JSON {"score": number, "confidence": number 0..1, "feedback": str}. '
                       "Lower the confidence if the answer is ambiguous or does not fit the criteria.", json_mode=True))
    if data and "score" in data:
        return {"score": max(0.0, min(1.0, float(data["score"]))), "confidence": float(data.get("confidence", 0.6)), "feedback": data.get("feedback", "")}
    kws = [k.lower() for k in (keywords or [])]
    if not answer.strip():
        return {"score": 0.0, "confidence": 0.95, "feedback": "No answer given."}
    hit = sum(1 for k in kws if k in answer.lower())
    frac = hit / len(kws) if kws else 0
    score = round(frac * 3) / 3
    conf = 0.9 if frac in (0, 1) and len(answer.split()) >= 4 else 0.55   # partial coverage = ambiguous -> flag
    return {"score": score, "confidence": conf, "feedback": f"Matched {hit}/{len(kws)} key ideas."}


# ---------------------------------------------------------------- teacher recommendations
def teaching_recs(subject, class_mastery, groups):
    weak = sorted(class_mastery.items(), key=lambda x: x[1])[:2]
    data = _json(_call(f"Subject {subject}. Class topic mastery: {class_mastery}. Groups: {groups}. "
                       'Give 3 short, concrete teaching recommendations. Return JSON ["..."]', json_mode=True))
    if isinstance(data, list) and data:
        return data[:3]
    recs = [f"Re-teach '{t}' ({m}% class mastery) with a worked example before the next test." for t, m in weak]
    if groups.get("needs_support"):
        recs.append(f"Pair {groups['needs_support']} student(s) needing support with targeted practice from the intervention dashboard.")
    return recs
