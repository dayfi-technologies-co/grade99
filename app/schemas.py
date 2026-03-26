from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


Difficulty = Literal["easy", "medium", "hard", "general"]


class TopicSyncRequest(BaseModel):
    exam: str
    subject: str
    year: int
    source_url: str | None = None


class GenerateRequest(BaseModel):
    exam: str
    subject: str
    year: int
    difficulty: Difficulty = "general"
    topic: str = "All Topics"
    count: int = Field(default=40, ge=1, le=100)
    user_id: str | None = None
    save_to_db: bool = True


class QuestionOut(BaseModel):
    id: str
    exam: str
    subject: str
    year: int
    difficulty: str
    topic: str
    question: str
    options: dict[str, str]
    correctAnswer: str
    explanation: str
    learningOutcomes: list[str]


class GenerateResponse(BaseModel):
    status: str
    generatedAt: datetime
    total: int
    filters: dict
    questions: list[QuestionOut]
    message: str = ""

