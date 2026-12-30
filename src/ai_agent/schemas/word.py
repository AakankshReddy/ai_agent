from pydantic import BaseModel


class CompleteRequest(BaseModel):
    pattern: str


class Prediction(BaseModel):
    word: str
    score: float


class CompleteResponse(BaseModel):
    pattern: str
    results: list[Prediction]
