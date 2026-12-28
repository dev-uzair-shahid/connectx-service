"""Pydantic schemas for attachment analysis."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

AttachmentCategory = Literal["document", "image", "code", "archive", "other"]


class AttachmentSummarizeRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=128)
    size_bytes: int = Field(gt=0)
    text_preview: str | None = Field(default=None, max_length=4000)


class AttachmentSummarizeResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    filename: str
    category: AttachmentCategory
    summary: str
    safety_note: str
    model: str
    prompt_version: str
