from __future__ import annotations

import json
import random
import uuid
from typing import Any

import requests

from .config import settings


def _build_topic_plan(topic: str, available_topics: list[str], count: int) -> list[str]:
    real_topics = [t for t in available_topics if t != "All Topics"]
    if not real_topics:
        real_topics = ["General"]

    if topic == "All Topics":
        full = count // len(real_topics)
        rem = count % len(real_topics)
        plan = real_topics * full + random.sample(real_topics, rem)
        random.shuffle(plan)
        return plan

    if topic not in real_topics:
        raise ValueError(f"Topic '{topic}' is not available in syllabus topics.")
    return [topic] * count


def _prompt(exam: str, subject: str, year: int, difficulty: str, batch_topics: list[str]) -> str:
    topics_json = json.dumps(batch_topics, ensure_ascii=True)
    return f"""
Generate exam questions for {exam.upper()} {subject.title()} {year}.
Difficulty: {difficulty}
Return strict JSON only:
{{
  "questions": [
    {{
      "question": "string",
      "options": {{"A":"...", "B":"...", "C":"...", "D":"..."}},
      "correctAnswer": "A|B|C|D",
      "explanation": "string",
      "learningOutcomes": ["...", "..."]
    }}
  ]
}}
Generate exactly {len(batch_topics)} questions and map each question's focus to these topics in order:
{topics_json}
No markdown.
"""


def _call_openrouter(prompt: str) -> dict[str, Any]:
    if not settings.openrouter_api_key:
        raise RuntimeError("OPENROUTER_API_KEY is required for generation.")

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openrouter_model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }
    url = f"{settings.openrouter_base_url}/chat/completions"
    res = requests.post(url, headers=headers, json=payload, timeout=settings.request_timeout_seconds)
    res.raise_for_status()
    data = res.json()
    content = data["choices"][0]["message"]["content"]
    return json.loads(content)


def generate_questions(
    exam: str,
    subject: str,
    year: int,
    difficulty: str,
    topic: str,
    count: int,
    topics: list[str],
    batch_size: int = 10,
) -> list[dict[str, Any]]:
    plan = _build_topic_plan(topic=topic, available_topics=topics, count=count)

    out: list[dict[str, Any]] = []
    cursor = 0
    while cursor < count:
        batch_topics = plan[cursor : cursor + batch_size]
        response = _call_openrouter(_prompt(exam, subject, year, difficulty, batch_topics))
        raw_questions = response.get("questions", [])
        if len(raw_questions) != len(batch_topics):
            raise RuntimeError(
                f"Generator returned {len(raw_questions)} questions, expected {len(batch_topics)}."
            )

        for idx, q in enumerate(raw_questions):
            out.append(
                {
                    "id": f"{exam}_{subject}_{year}_{cursor + idx + 1:03d}_{uuid.uuid4().hex[:8]}",
                    "exam": exam,
                    "subject": subject,
                    "year": year,
                    "difficulty": difficulty,
                    "topic": batch_topics[idx],
                    "question": q["question"],
                    "options": q["options"],
                    "correctAnswer": q["correctAnswer"],
                    "explanation": q["explanation"],
                    "learningOutcomes": q["learningOutcomes"],
                }
            )
        cursor = len(out)

    return out

