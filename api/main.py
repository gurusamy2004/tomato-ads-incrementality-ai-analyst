from fastapi import FastAPI
from pydantic import BaseModel
from ai_analyst.analyst import answer_question

app = FastAPI(title="Tomato Ads AI Analyst API")

class AskRequest(BaseModel):
    question: str

class AskResponse(BaseModel):
    answer: str
    value: float | int | str | None = None
    sql: str

@app.post("/api/ask", response_model=AskResponse)
def ask_endpoint(req: AskRequest):
    return answer_question(req.question)