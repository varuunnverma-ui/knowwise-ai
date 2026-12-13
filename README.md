# KnowWise AI

AI-powered knowledge-gap detection and personalized learning for students and teachers.
Built with Django. Students answer MCQs and explain concepts in their own words; the app
reports which concepts they demonstrated, partly demonstrated, did not demonstrate, or may
misunderstand, then recommends what to study next.

Learning loop: **assess → analyze → recommend → practice → reassess**

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # demo accounts + DBMS "Normalization" dataset
python manage.py runserver
```

Open http://127.0.0.1:8000/ and log in:

| Role    | Username   | Password            |
|---------|------------|---------------------|
| Student | `student1` | `knowwise-demo-123` |
| Teacher | `teacher1` | `knowwise-demo-123` |

These are demo accounts only. Do not use them in a real deployment.

Run the tests: `python manage.py test`

## How it works

- `nlp_engine/` — preprocessing, keyword/phrase evidence, similarity, misconception rules,
  coverage formula `K = Σ(w·s) / Σw × 100`. Works with no model downloads (lexical similarity).
  Optional: spaCy lemmatization and Sentence Transformers (`requirements-nlp.txt`).
- `assessments/` — assessments, questions, attempts, answers, per-concept results.
- `subjects/` — subjects, topics, concepts, misconception rules, learning resources.
- `recommendations/` — ranks weak concepts and attaches linked resources.
- `progress/` — student and teacher dashboards.
- `accounts/` — custom user with `student` / `teacher` role, enforced server-side.

Teachers author content in the Django admin ("Manage content"). Public sign-up creates
students only; teacher accounts are created by an administrator
(`python manage.py createsuperuser`, then set the role in the admin).

## Important limits

- Scores are a learning-support estimate of the evidence in an answer, not a measure of ability.
  Do not use them alone for grading or ranking.
- Similarity thresholds in `nlp_engine/engine.py` are starting values. Calibrate them with
  teacher-reviewed sample answers.
- Teacher accounts with admin access can edit all content, not only their own subjects.
- Not yet built: enrollment/classes, revision scheduling, teacher-friendly authoring forms,
  charts. See the project guide for the full roadmap.

## MySQL

`pip install -r requirements-mysql.txt`, copy `.env.example` to `.env`, set `DB_ENGINE=mysql`
and the `DB_*` values, then run `python manage.py migrate`.

## Pushing to two GitHub accounts

```bash
git init -b main
git add . && git commit -m "Initial commit: KnowWise AI"
git remote add origin  https://github.com/<account-1>/knowwise-ai.git
git remote add second  https://github.com/<account-2>/knowwise-ai.git
git push -u origin main
git push second main
```
Create an empty repository on each account first. Each account needs its own login or token.
