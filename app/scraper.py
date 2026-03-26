from __future__ import annotations

from bs4 import BeautifulSoup
import requests


DEFAULT_TOPIC_FALLBACK: dict[tuple[str, str, int], list[str]] = {
    ("jamb", "maths", 2025): [
        "Number and Numeration",
        "Algebraic Processes",
        "Geometry and Mensuration",
        "Trigonometry",
        "Statistics and Probability",
    ],
    ("jamb", "english", 2025): [
        "Comprehension",
        "Lexis and Structure",
        "Oral Forms",
        "Grammar Usage",
    ],
    ("waec", "physics", 2024): [
        "Measurement",
        "Motion",
        "Heat",
        "Waves",
        "Electricity",
    ],
}


def scrape_topics(exam: str, subject: str, year: int, source_url: str | None = None) -> list[str]:
    """
    Best-effort topic scraper:
    - If source_url is provided, parse list items/headings for topics.
    - If scrape fails, return sensible fallback topics.
    """
    key = (exam.lower(), subject.lower(), int(year))
    if not source_url:
        return DEFAULT_TOPIC_FALLBACK.get(key, [])

    try:
        res = requests.get(source_url, timeout=30)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        candidates: list[str] = []
        for tag in soup.select("li, h2, h3, strong"):
            text = " ".join(tag.get_text(strip=True).split())
            if len(text) < 4 or len(text) > 120:
                continue
            if text.lower() in {"home", "about", "contact"}:
                continue
            candidates.append(text)

        dedup: list[str] = []
        seen = set()
        for item in candidates:
            low = item.lower()
            if low in seen:
                continue
            seen.add(low)
            dedup.append(item)

        return dedup[:30] if dedup else DEFAULT_TOPIC_FALLBACK.get(key, [])
    except Exception:
        return DEFAULT_TOPIC_FALLBACK.get(key, [])

