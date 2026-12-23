"""Conversational AI Patient Information Assistant endpoints."""

from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.models import User
from app.schemas import AIChatRequest, AIChatResponse
from app.services.ai_assistant_service import process_assistant_message, reset_session

router = APIRouter(prefix="/api/ai", tags=["AI Patient Assistant"])


@router.post("/chat", response_model=AIChatResponse)
def chat_with_assistant(
    payload: AIChatRequest,
    _: User = Depends(get_current_user),
):
    """Collect conversational patient data, extract structured fields, and request confirmation."""
    result = process_assistant_message(
        message=payload.message,
        session_id=payload.session_id,
        current_draft=payload.current_draft,
        confirm_requested=payload.confirm_requested,
    )
    return AIChatResponse(**result)


@router.post("/reset")
def reset_assistant_session(
    session_id: str,
    _: User = Depends(get_current_user),
):
    """Reset the conversational state for a given AI assistant session."""
    reset_session(session_id)
    return {"status": "reset", "session_id": session_id}
