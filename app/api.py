from fastapi import FastAPI
from pydantic import BaseModel, Field

from .agent import run_agent_async

app = FastAPI()

class AskRequest(BaseModel):
    message: str = Field(min_length=1)

@app.post("/ask")
async def ask(request: AskRequest):
    result = await run_agent_async(request.message)

    return {"answer": result}