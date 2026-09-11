from pydantic import BaseModel


class SemanticMatchResult(BaseModel):
    score: float
    explanation: str
