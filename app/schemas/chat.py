"""Pydantic contracts for the AI chat copilot feature."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ChatTone = Literal["concise", "friendly", "professional"]


class ChatMessageInput(BaseModel):
    sender: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("sender", "text")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be empty or whitespace")
        return stripped


class ChatSuggestRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    room_id: str = Field(alias="roomId", min_length=1, max_length=64)
    messages: list[ChatMessageInput] = Field(min_length=1, max_length=50)
    tone: ChatTone = "concise"

    @field_validator("room_id")
    @classmethod
    def room_id_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("roomId must not be empty or whitespace")
        return stripped


class ChatSuggestResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    suggestions: list[str]
    summary: str
    model: str
    prompt_version: str = Field(alias="promptVersion")
