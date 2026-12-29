
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Literal
from backend.inference import generate_response, get_available_models
from backend.model_manager import stop_model
from backend.memory import (
    initialize_memory,
    save_message,
    get_history,
    get_all_sessions,
    delete_session
)
from backend.web_search import build_web_context, needs_web_search, search_web
from backend.system_info import is_datetime_only, system_context
from fastapi.middleware.cors import CORSMiddleware
from uuid import uuid4
app = FastAPI(title="SureAI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.on_event("startup")
def startup_event():
    initialize_memory()


@app.on_event("shutdown")
def shutdown_event():
    stop_model()
@app.post("/sessions") 
def create_session():
    return {
        "session_id": str(uuid4()),
        "message": "New conversation created"
    }


@app.get("/models")
def list_models():
    return {
        "models": get_available_models()
    }

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    model_id: str
    web_search: Literal["auto", "on", "off"] | bool = "auto"


@app.get("/web-search")
def web_search_preview(q: str):
    results = search_web(q, max_results=5)
    return {"query": q, "results": results}

@app.get("/")
def home():
    return {
        "project": "ARVIND AI",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}




@app.post("/chat")
def chat(request: ChatRequest):
    try:
        # Generate a new session ID if not provided
        session_id = request.session_id or str(uuid4())

        # Retrieve conversation history
        history = get_history(session_id, limit=10)

        # Add current message
        messages = history + [
            {"role": "user", "content": request.message}
        ]

        # Local system clock first: exact date/time answers need no internet.
        clock_context = system_context(request.message)

        # Optional free web search (no API key required), skipped for pure clock questions.
        mode = request.web_search
        if isinstance(mode, bool):
            mode = "on" if mode else "off"
        sources: list[dict[str, str]] = []
        if not is_datetime_only(request.message):
            if mode == "on" or (mode == "auto" and needs_web_search(request.message)):
                sources = search_web(request.message, max_results=5)

        context = "\n\n".join(
            part for part in (clock_context, build_web_context(sources) if sources else None) if part
        ) or None

        # Generate AI response
        answer = generate_response(messages, request.model_id, context=context)

        # Save conversation
        save_message(session_id, "user", request.message)
        save_message(session_id, "assistant", answer)

        return {
            "session_id": session_id,
            "user_message": request.message,
            "ai_response": answer,
            "memory_messages": len(history),
            "web_sources": sources,
            "used_system_clock": bool(clock_context),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/{session_id}/history")
def session_history(session_id: str):
    history = get_history(session_id, limit=1000)

    return {
        "session_id": session_id,
        "total_messages": len(history),
        "history": history
    }
    
    
@app.get("/sessions")
def list_sessions():
    return {
        "sessions": get_all_sessions()
    }


@app.delete("/sessions/{session_id}")
def remove_session(session_id: str):
    deleted = delete_session(session_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    return {
        "success": True,
        "message": "Chat deleted successfully",
        "session_id": session_id
    }
