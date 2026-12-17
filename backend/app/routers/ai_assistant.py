from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import AIChatRequest, AIChatResponse, AIConfirmRequest
from app.security import get_current_user
from app.services.ai_agent import execute_confirmed_ai_action, process_ai_chat

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


@router.get("/status")
def get_ai_status(_current_user: User = Depends(get_current_user)):
    live = bool(settings.GEMINI_API_KEY)
    return {
        "mode": "live_gemini" if live else "demo_mode",
        "model_name": settings.GEMINI_MODEL if live else "demo-nlp-fallback",
        "gemini_configured": live,
        "notice": (
            f"Connected to Google Gemini ({settings.GEMINI_MODEL})."
            if live
            else "Running in clearly labeled Demo Mode because GEMINI_API_KEY is not configured. Database queries and human-confirmed actions remain fully operational."
        ),
    }


@router.post("/chat", response_model=AIChatResponse)
def chat_with_assistant(
    payload: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return process_ai_chat(db, current_user, payload.message, payload.history)


@router.post("/confirm")
def confirm_ai_action(
    payload: AIConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return execute_confirmed_ai_action(db, current_user, payload)
