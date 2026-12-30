from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from ai_agent.api.dependencies import MockAgent, get_agent
from ai_agent.schemas.word import CompleteRequest, CompleteResponse, Prediction
from ai_agent.services.validation import matches, normalize_pattern

app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/complete", response_model=CompleteResponse)
def complete(
    request: CompleteRequest,
    agent: Annotated[MockAgent, Depends(get_agent)],
) -> CompleteResponse:
    try:
        pattern = normalize_pattern(request.pattern)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    results = [
        Prediction(word=word, score=0)
        for word in agent.complete(pattern)
        if matches(word, pattern)
    ]
    return CompleteResponse(pattern=pattern, results=results)
