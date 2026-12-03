# Ustoz Radar — HANDOFF (read this first, then continue from "NEXT STEPS")

> Track: **EdTech** · AKHU Hackathon League 2 (Al-Khwarizmi Univ., Uzbekistan) · must use LLMs · free tools only.
> Source spec: `Ustoz Radar.pdf` (51 pages, a Q&A product-design chat; every rule below comes from it).
> Last updated: 2026-12-02 08:50 (Tashkent). Update the STATUS + LOG sections at the end of every session.

## 1. What it is (one sentence for the pitch)
A **shared learning & assessment environment for a whole class**: teacher uploads materials → students learn with a **Socratic AI tutor** → teacher-approved tests (same questions for all) → **fair, explainable ranking** → teachers see **class-wide misconceptions** ("4 of 8 students mix up sum and product of roots") and fix them in one click; students, parents and school admins each get a role-appropriate (privacy-aware) view.

Judging rubric (from earlier handoff): Functionality 25, Innovation 20, Relevance 20, Technical 15, Presentation 10, Impact 10. → polished demo path beats feature count.

## 2. HOW TO RUN (works offline, no API key)
```bash
cd ustoz-radar
pip install -r requirements.txt pytest
cd backend && uvicorn main:app --port 8000      # open http://localhost:8000
# tests (12 ranking / weekly-stats / privacy tests):  cd .. && python -m pytest -q tests
```
- First start creates + seeds `backend/ustoz.db`. **Delete it to reset demo data** (`rm backend/ustoz.db`).
- Optional real LLM: copy `.env.example` → export `GEMINI_API_KEY` (free tier, Google AI Studio) and `GEMINI_MODEL`. Without a key every AI feature uses a deterministic **mock** (same JSON shapes) so the demo can never break. Any Gemini error silently falls back to mock. (`.env` is NOT auto-loaded: export the vars in the shell or add python-dotenv.)
- No login: the top-bar "Demo user" dropdown switches role (sends `X-User-Id`). Demo users: 5 Aziz (student, the story character), 2 Dilnoza (Math teacher), 3 Bobur (Physics teacher), 20 Gulchehra (Biology teacher), 4 Rahima (Aziz's parent), 1 Ulugbek (admin).
- Deploy free: Render / HF Spaces (Docker) — run `uvicorn main:app --host 0.0.0.0 --port $PORT` from `backend/`. SQLite file is ephemeral there = fine (reseeds).

## 3. Stack & layout
FastAPI + SQLite (single lock-serialised connection, `db.SafeDB`) · vanilla JS SPA (no build) · Gemini REST via httpx (optional).
```
backend/main.py     all API routes (student / tutor / tests / teacher / parent / admin)
backend/ranking.py  ranking engine + class/topic mastery + alerts + misconception analytics
backend/stats.py    week-over-week stats: student_stats(), class_stats(), window(), daily() (uses ranking `as_of` time travel)
backend/llm.py      Gemini calls + mock fallback: tutor, judge_check, generate_test, grade_written, teaching_recs
backend/db.py       schema + deterministic demo seed (random.Random(42))
backend/bank.py     materials, question bank, MISC (wrong-option -> misconception label), MISC_HINT
frontend/app.js     shell, router, i18n dict, tutor, test taking, teacher class page, parent/admin
frontend/views.js   statistics views: student home, student Progress report, teacher overview, teacher Insights tab
frontend/charts.js  dependency-free SVG/HTML chart helpers: ring, groupedBars, lineChart, sparkline, meter, contribBar, delta, animateCharts
frontend/style.css  design system (tokens at top)
tests/test_ranking.py
```
Design (v2, redesigned 2026-12-02): palette fixed by the team - graphite `#111827`, gray `#E5E7EB`, electric blue `#2563EB`, white. Look: dark graphite sidebar with blue active pill, hero cards (graphite→deep-blue gradient), soft-elevated white cards (radius 16), Inter font (Google Fonts, falls back to system), animated bars/rings/lines (respects prefers-reduced-motion). Change badges: blue ▲ = better, red ▼ = worse, gray = flat/new. Chart colours: this week = blue, last week = gray `#C3CAD5`, class average = gray bar / ◇ marker.

## 4. PRODUCT RULES (confirmed in the PDF — implemented unless marked ✗)
**Roles**: student, teacher, institution admin, parent. Launch market: general schools; structure Institution→year→grade→class→subjects.
**Ranking (real-time, per subject, within class; parallel classes shown as aggregates only)**
- Overall = 40% tests + 25% understanding + 20% personal growth + 10% assignments + 5% participation.
- Understanding = 40% tests + 25% assignments + 25% AI-tutor understanding checks + 10% teacher rubric (→ 10 / 6.25 / 6.25 / 2.5 of overall).
- Tests: difficulty-weighted average Easy×1 Medium×2 Hard×3; **latest attempt counts**; practice quizzes never count.
- Assignments: −10% of earned score per **calendar day** late (after exact teacher deadline), floor 0, teacher can excuse.
- Rubric: Beginning=1 … Advanced=4 → score = level/4.
- Growth: % change vs previous result in the same subject; if previous = 0 use baseline; positive cap +100%. **ASSUMPTION (PDF silent on negative growth/0-100 mapping):** growth_score = clamp(50 + g/2, 0, 100) (0% → 50 neutral, −100% → 0, +100% → 100).
- Participation: completed learning activities / total (equal points; chatting does not count).
- Missing component → weights re-normalised; ranking labelled **Provisional** (with evidence-completeness %) until all 5 components have ≥1 evidence item.
**Tests**: AI drafts from materials (teacher picks topics/count; AI suggests difficulty, teacher confirms) → teacher edits/removes/reorders → student-view preview → publish now or schedule. Same questions for all, per-student shuffle of question & option order, timer (teacher-set), autosave + resume, attempts set by teacher, server-side time check. Types in UI: mcq, tf, fill, written. Written answers: AI grades + confidence; confidence < 0.70 → flagged; student can challenge; teacher decision final and recomputes score → ranking.
**AI tutor**: Socratic, prioritises teacher materials, labels "general knowledge" when outside them, answers in student's chosen language (uz/ru/en). Teachers see only summaries (topics/counts), never chats. Tutor "understanding checks" become evidence.
**Misconceptions**: one wrong answer ≠ misconception. `possible` = tagged wrong option once; `confirmed` = same label ≥2 times OR failed tutor check on that topic. Teacher can assign targeted practice to every affected student in one click (personal practice quiz, no ranking effect, tracked in Interventions).
**Alerts** (intervention dashboard): worst weak topic per student + declining performance (>10% drop), each with evidence and recommended action.
**Materials**: new upload = new version, hidden from students until teacher approves; old versions kept.
**Parent**: summary only (subject scores, strengths/weak topics, growth, notifications, meeting request to teacher). No tutor chats. In-app notifications only (MVP).


## 4C. STUDENT PROGRESS, RANKING PRIVACY & WEEKLY STATS (added 2026-12-02, from the team's spec)
Student sees (route `#/progress/<cs_id>`, API `GET /api/student/stats/{cs}`): score & progress per subject, topic strengths/weaknesses (with last-week tick + anonymous class-average marker), personal growth vs previous result, own rank + score, rank/score over time, "points to next rank", score composition (points each component contributes after re-weighting + "biggest opportunity"), rule-based insights, week-vs-week KPIs and daily-activity bars.
**Privacy rules (enforced + tested):** a student payload never contains another student's name/id/score; class averages (test bars, topic ◇ marker) are only returned when the class has >= `MIN_GROUP` (5) students; wrong role -> 403.
Teacher Insights tab (default tab of a class, `GET /api/teacher/stats/{cs}`): 6 KPIs this week vs last week, activity-by-day bars, class-average trend (5 weekly points), topic mastery now vs last week, student groups last week vs now, biggest risers/fallers (names allowed for teachers), "no activity this week" callout. Teacher overview cards show class average + delta + sparkline.
**"Week" definition:** rolling 7 days (this week = last 7 days, last week = days 7-14). Rank/score history is REAL: `ranking.*(as_of=ISO)` recomputes using only evidence timestamped <= as_of (participation has no timestamp, so it is not time-travelled - known small inaccuracy).
Activity counted = AI-tutor student messages + understanding checks + any attempts (incl. practice) + homework submissions. Seed adds 2 archived "weekly practice" tests per class (feed topic mastery and weekly stats, never ranking) and 14 days of tutor messages.

## 4D. BIOLOGY (added 2026-12-02)
- Third subject: classes cs 5 (9-A) and cs 6 (9-B), teacher id 20 Gulchehra. Topics: Cell structure, Photosynthesis, Cellular respiration, Genetics basics (2 written questions). Content in `backend/bank.py` (MATERIALS, BANK, MISC, MISC_HINT).
- Seed: Biology rows are appended last so the Math/Physics random seed is unchanged. Aziz is strong in Biology (+0.30 ability): #1/8, 88.9. Misconception examples: "Thinks plants do not respire" (4 students, 2 confirmed).
- Tutor welcome examples per subject: `EXAMPLE_Q` in app.js. Adding another subject = add MATERIALS+BANK+MISC in bank.py, a class_subjects row and teacher in db.py (append last).

## 4E. PROFILES, LIBRARY & TO-DO (added 2026-12-02)
- Route `#/profile[/todo|/library]` for every role (sidebar avatar links there). Code: `backend/userprofile.py` (module is NOT named `profile`: that clashes with the stdlib), `frontend/profile.js`, avatars generator `tools/make_avatars.py` -> `frontend/avatars/u<ID>.svg` (imaginary flat-illustration portraits for all 19 demo users, no real people; re-run the script to tweak looks).
- Tables (created idempotently by `userprofile.setup`): `profiles` (bio, phone, email, goal, interests, avatar data-URL), `todos`, `library` (kind material|note|link).
- API: `GET/PUT /api/profile`, `POST/DELETE /api/profile/avatar` (PNG/JPEG/WEBP data URL < ~450KB, client crops to 320px), `GET /api/avatar/{id}` (custom photo or default SVG), `GET/POST /api/todos`, `PATCH/DELETE /api/todos/{id}`, `GET/POST /api/library`, `PUT/DELETE /api/library/{id}`, `GET /api/library/available`.
- To-do = personal tasks + read-only "From school" items (student: open tests/assignments; teacher: grading inbox, interventions, materials to approve). Library: saved class materials (access-checked: enrolled/owned and approved), personal notes, links. Badges computed server-side (student: first test, perfect score, top 3, curious, active week, climber; teacher: author, builder, inbox zero, mentor, multi-class).
- Privacy: students never receive other students' ids; avatar endpoint is unauthenticated by id (demo). Todos/library are strictly per-user (404 otherwise).
- Not done: profile photos in more places (home cards, parent page), full uz/ru strings for the profile pages, todo reminders/notifications, material file upload.

## 5. STATUS
Working end-to-end (verified by Playwright, zero console errors; 7 unit tests green):
- [x] Student: home (subject cards w/ rank + provisional chip, timeline, AI recommendations), subject page (score breakdown, mastery radar, lessons, tests), Socratic tutor + understanding check, test taking (timer/autosave/shuffle), results (review, weak topics, challenge button), practice quizzes, progress page
- [x] Teacher: overview, class table w/ rank/groups/components, student drawer + rubric observation, **Misconception radar**, parallel-class comparison, AI teaching tips, materials versioning/approval, AI test wizard (draft→edit→preview→publish), interventions, grading review
- [x] **Student Progress report + week-over-week stats (student & teacher), redesigned UI (v2)**
- [x] Parent dashboard + contact teacher · [x] Admin overview (school analytics, teacher activity)
- [x] i18n of nav + key labels (uz/ru/en); tutor replies in chosen language (mock has 3 languages)

## 6. KNOWN GAPS / NEXT STEPS (priority order for the hackathon)
0. Visual polish still open: teacher Insights/student Progress cards in 2-col grids can have uneven heights; parent + admin pages only restyled via CSS (no charts yet - add week-over-week deltas there); full-page Uzbek/Russian strings for new stats views (they are English-only); Inter font needs internet (system fallback otherwise).
1. **Do NOT add features until the 3-minute demo script (section 7) is rehearsed.** Then in this order:
2. Test with a real `GEMINI_API_KEY`: tutor, test drafting, written grading (prompts in `llm.py`; verify JSON parsing & Uzbek quality). Add a retry/second provider (Groq/OpenRouter) if rate-limited.
3. Full i18n of every UI string (only nav/key labels done) and Uzbek/Russian question bank.
4. Pitch assets: architecture diagram, README screenshots, 3-min deck, backup screen recording.
5. Real auth (currently demo header `X-User-Id` — **never deploy publicly as "secure"**); password/JWT or class-code join + parent connection codes UI (`parent_links.code` exists; `/api/parent/link` exists, no UI).
6. Not built (in PDF): admin setup wizard & CSV/Excel import with preview, academic-year promotion workflow, admin roles/permissions, matching & multi-step problem question types, grace period/extension UI (table `extensions` exists, no endpoint), material file upload (PDF/slides → text; currently paste text), per-student/per-test ranking history charts, institution-wide & subject ranking views, term-based baselines, notification preferences, AI-approved lesson content (study guides) workflow.
7. Small: `datetime.utcnow()` deprecation warnings; draft test `topics` accepts only existing topics; `flagged` review lists across all teacher classes.

## 7. 3-MINUTE DEMO SCRIPT (all data is seeded; reset with `rm backend/ustoz.db`)
1. (20s) Hook: "A teacher of 30 students can't see who misunderstands *what* until the exam." Show Teacher → Dilnoza → Math 9-A → **Misconception radar**: "4/8 students mix up sum and product of roots".
2. (40s) Switch to **Aziz** (student): home shows rank #6, Math *Verified*, Physics *Provisional (80% evidence)*. Open AI Tutor, ask "What is the sum of roots in Vieta's theorem?" → Socratic reply labelled "Based on your teacher's material"; answer the understanding check.
3. (40s) Aziz starts open **Math Test 3** (timer, shuffled) → submit → result with explanations, weak topics, "request teacher review" on written answers.
4. (40s) Switch to Dilnoza: class table re-ranked in real time; click Aziz → score breakdown, add rubric observation; Interventions shows evidence-backed alert → **Assign targeted practice**; Grading review for AI-unsure written answers.
5. (20s) Create test with AI (topics→draft→edit→preview→publish). (10s) Parent view (summary, no chats) + Admin overview. (10s) Impact + responsible-AI note: teacher-approved content, human review of uncertain grades, no chat surveillance, ranking is explainable.

## 8. DECISION LOG
- 2026-12-01: previous session left backend skeleton (ranking, db, llm, bank, main) — reviewed, kept, extended.
- 2026-12-02: added misconception tagging + analytics + remedial endpoint, alert de-noising, ownership checks (challenge/review/approve), answer ids in results, open seeded Test 3, thread-safe DB (fixed SQLite 500s under concurrent requests), complete frontend, 7 unit tests, this handoff.
- 2026-12-02 (session 2): added `stats.py`, `as_of` time travel in ranking, student Progress report, teacher Insights tab, week-over-week bars/deltas, full UI redesign (new style.css, charts.js, views.js), 5 new tests (12 total), seeded 2 weeks of activity. Fixed shadowing risk by importing stats as `wk` in main.py (main.py uses `st` as a local variable name).
- Growth→score mapping and 70% flag threshold are our assumptions (PDF silent).
- 2026-12-02 (session 3): Biology subject (teacher 20); profiles with generated avatars, library, to-do, badges (4E).

## 9. DEPLOYMENT (added 2026-12-03)
- Netlify hosts static files only, so: backend -> Render (free, `render.yaml`), frontend -> Netlify. `netlify.toml` runs `deploy/build_netlify.sh`, which copies the frontend to `dist/` (index.html at root, assets under `/static/`) and writes `dist/_redirects` proxying `/api/*` to the Render URL (env var `BACKEND_URL`). No CORS needed.
- Render alone also works (the backend serves the frontend). Free tier sleeps after ~15 min idle (first request ~50 s) and SQLite resets on restart (it reseeds) - wake it before a demo. Netlify proxy times out at ~26 s, so wake the backend first.
- Optional `GEMINI_API_KEY` env var on Render; without it the offline mock is used.
