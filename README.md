# Railway-Ready Exam Question Server

FastAPI backend for generating exam questions (non-Gemini), scraping topics, and saving to Supabase Postgres.

## Features

- Generate and save questions to DB
- Difficulty supports `easy`, `medium`, `hard`, and `general`
- Topic supports `All Topics` or a specific topic
- Topic list from scraping endpoint + DB catalog
- Railway deployment ready (`Dockerfile`, `railway.json`)

## Quick Start (Local)

1. Create env:
   - `cp .env.example .env`
   - Fill `DATABASE_URL` and `OPENROUTER_API_KEY`

2. Install/run:
   - `python3 -m venv .venv`
   - `source .venv/bin/activate`
   - `pip install -r requirements.txt`
   - `uvicorn app.main:app --reload --port 8000`

3. Test:
   - `GET /health`
   - `POST /api/topics/sync`
   - `POST /api/questions/generate-and-save`

## Core Endpoints

### Sync topics (scrape + save)

`POST /api/topics/sync`

```json
{
  "exam": "jamb",
  "subject": "maths",
  "year": 2025,
  "source_url": "https://example.com/jamb-maths-syllabus"
}
```

### Read topics

`GET /api/topics?exam=jamb&subject=maths&year=2025`

### Generate and save questions

`POST /api/questions/generate-and-save`

```json
{
  "exam": "jamb",
  "subject": "maths",
  "year": 2025,
  "difficulty": "general",
  "topic": "All Topics",
  "count": 40,
  "save_to_db": true
}
```

## Railway Deploy Steps

1. Push `server/` to GitHub repo.
2. In Railway: New Project -> Deploy from GitHub -> choose repo.
3. Set Root Directory to `server`.
4. Add environment variables from `.env.example`.
5. Deploy.

## Important

- Do not expose DB password or secret keys in code.
- Your provided Supabase publishable key is for client-side usage and is not sufficient for Postgres writes.
- You must set the real `DATABASE_URL` password in Railway Variables.

