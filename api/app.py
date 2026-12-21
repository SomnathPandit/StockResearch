from fastapi import FastAPI
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv(override=True)


app = FastAPI(title="Stock Research API")


class ResearchRequest(BaseModel):
    ticker: str | None = Field(default=None, min_length=1, max_length=20)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str = Field(default="research-chat", min_length=1, max_length=100)


class AgentResponse(BaseModel):
    response: str


@app.post("/doResearch", response_model=AgentResponse)
def research(request: ResearchRequest | None = None) -> AgentResponse:
    from main import doResearch
    response=doResearch(request.ticker if request else None)
    if response is None:
        raise RuntimeError("The chat agent returned no response.")
    response_text = "\n".join(
        item["text"]
            for item in response
            if isinstance(item, dict) and item.get("type") == "text"
        )
    return AgentResponse(response=response_text)


@app.post("/doChat", response_model=AgentResponse)
def chat(request: ChatRequest) -> AgentResponse:
    from main import doChat

    response = doChat(request.message, request.session_id)
    if response is None:
        raise RuntimeError("The chat agent returned no response.")
    response_text = "\n".join(
        item["text"]
            for item in response
            if isinstance(item, dict) and item.get("type") == "text"
        )
    return AgentResponse(response=response_text)
