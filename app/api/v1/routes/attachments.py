"""Attachment analysis endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.attachment import AttachmentSummarizeRequest, AttachmentSummarizeResponse
from app.services.attachment_analyzer import analyze_attachment

router = APIRouter(prefix="/attachments", tags=["attachments"])


@router.post(
    "/summarize",
    response_model=AttachmentSummarizeResponse,
    response_model_by_alias=True,
)
async def summarize_attachment(
    payload: AttachmentSummarizeRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> AttachmentSummarizeResponse:
    return await analyze_attachment(payload, settings)
