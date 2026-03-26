from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import Question, SessionLocal, TopicCatalog, init_db
from .generator import generate_questions
from .schemas import GenerateRequest, GenerateResponse, QuestionOut, TopicSyncRequest
from .scraper import scrape_topics


app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": settings.app_name}


@app.post("/api/topics/sync")
def sync_topics(payload: TopicSyncRequest) -> dict:
    topics = scrape_topics(
        exam=payload.exam,
        subject=payload.subject,
        year=payload.year,
        source_url=payload.source_url,
    )
    if not topics:
        raise HTTPException(status_code=404, detail="No topics found from scrape/fallback.")

    db = SessionLocal()
    try:
        db.query(TopicCatalog).filter(
            TopicCatalog.exam == payload.exam.lower(),
            TopicCatalog.subject == payload.subject.lower(),
            TopicCatalog.year == payload.year,
        ).delete()
        for t in topics:
            db.add(
                TopicCatalog(
                    exam=payload.exam.lower(),
                    subject=payload.subject.lower(),
                    year=payload.year,
                    topic=t,
                    source_url=payload.source_url or "",
                )
            )
        db.commit()
        return {"status": "success", "total_topics": len(topics), "topics": ["All Topics", *topics]}
    finally:
        db.close()


@app.get("/api/topics")
def get_topics(
    exam: str = Query(...),
    subject: str = Query(...),
    year: int = Query(...),
) -> dict:
    db = SessionLocal()
    try:
        rows = (
            db.query(TopicCatalog)
            .filter(
                TopicCatalog.exam == exam.lower(),
                TopicCatalog.subject == subject.lower(),
                TopicCatalog.year == year,
            )
            .all()
        )
        topics = [r.topic for r in rows]
        return {"topics": ["All Topics", *topics]}
    finally:
        db.close()


@app.post("/api/questions/generate-and-save", response_model=GenerateResponse)
def generate_and_save(payload: GenerateRequest) -> GenerateResponse:
    db = SessionLocal()
    try:
        topic_rows = (
            db.query(TopicCatalog)
            .filter(
                TopicCatalog.exam == payload.exam.lower(),
                TopicCatalog.subject == payload.subject.lower(),
                TopicCatalog.year == payload.year,
            )
            .all()
        )
        topics = ["All Topics", *[r.topic for r in topic_rows]]
        if len(topics) == 1:
            # Auto bootstrap with fallback scrape.
            scraped = scrape_topics(payload.exam, payload.subject, payload.year)
            if scraped:
                for t in scraped:
                    db.add(
                        TopicCatalog(
                            exam=payload.exam.lower(),
                            subject=payload.subject.lower(),
                            year=payload.year,
                            topic=t,
                            source_url="fallback",
                        )
                    )
                db.commit()
                topics = ["All Topics", *scraped]

        generated = generate_questions(
            exam=payload.exam.lower(),
            subject=payload.subject.lower(),
            year=payload.year,
            difficulty=payload.difficulty,
            topic=payload.topic,
            count=payload.count,
            topics=topics,
        )

        if payload.save_to_db:
            for q in generated:
                db.add(
                    Question(
                        external_id=q["id"],
                        exam=q["exam"],
                        subject=q["subject"],
                        year=q["year"],
                        difficulty=q["difficulty"],
                        topic=q["topic"],
                        question_text=q["question"],
                        options=q["options"],
                        correct_answer=q["correctAnswer"],
                        explanation=q["explanation"],
                        learning_outcomes=q["learningOutcomes"],
                        source="generated",
                    )
                )
            db.commit()

        return GenerateResponse(
            status="success",
            generatedAt=datetime.now(timezone.utc),
            total=len(generated),
            filters=payload.model_dump(),
            questions=[QuestionOut(**q) for q in generated],
            message="Questions generated and saved to database.",
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        db.close()

