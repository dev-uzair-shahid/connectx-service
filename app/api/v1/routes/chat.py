"""Thin HTTP route for AI chat copilot suggestions."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.chat import ChatSuggestRequest, ChatSuggestResponse
from app.services.chat_copilot import suggest_chat_replies

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/suggest", response_model=ChatSuggestResponse)
async def suggest_replies(
    payload: ChatSuggestRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatSuggestResponse:
    return await suggest_chat_replies(payload, settings)
