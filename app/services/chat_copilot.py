"""Chat copilot service orchestrating prompt loading, provider calls, and parsing."""

import json
import logging

from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.errors import ProviderError
from app.prompts import load_prompt
from app.providers import FakeProvider, LLMRequest, get_provider
from app.schemas.chat import ChatMessageInput, ChatSuggestRequest, ChatSuggestResponse, ChatTone

logger = logging.getLogger(__name__)

PROMPT_NAME = "chat_suggest"
PROMPT_VERSION = "v1"


class _ParsedCopilotOutput(BaseModel):
    suggestions: list[str]
    summary: str


def _summarize_snippet(text: str, max_len: int = 80) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= max_len:
        return collapsed
    return f"{collapsed[: max_len - 3].rstrip()}..."


def _build_offline_output(
    room_id: str,
    messages: list[ChatMessageInput],
    tone: ChatTone,
) -> _ParsedCopilotOutput:
    last = messages[-1]
    snippet = _summarize_snippet(last.text)
    sender = last.sender
    is_question = "?" in last.text

    if tone == "friendly":
        second = (
            f"Great question, {sender}! Let me check and reply in #{room_id} soon."
            if is_question
            else f"Love this update, {sender}! Looks good on my end — let's keep moving."
        )
        suggestions = [
            f'Hey {sender}! Thanks for sharing — I will jump on "{snippet}" right away.',
            second,
            f"Appreciate the heads-up, {sender}! Happy to help if anything else pops up.",
        ]
    elif tone == "professional":
        second = (
            f"Acknowledged, {sender}. I will verify the details and report back in #{room_id}."
            if is_question
            else f"Confirmed, {sender}. Please proceed as outlined and flag any blockers."
        )
        suggestions = [
            (
                f"Thank you for the update, {sender}. "
                f'I am reviewing "{snippet}" and will confirm next steps shortly.'
            ),
            second,
            (
                f"Understood, {sender}. "
                f"I have noted this for #{room_id} and will follow up with a status update."
            ),
        ]
    else:
        second = (
            f"Checking now, {sender}; will reply in #{room_id} shortly."
            if is_question
            else f"Got it, {sender}. Looks good to proceed."
        )
        suggestions = [
            f'On it, {sender} — reviewing "{snippet}" now.',
            second,
            f"Acknowledged, {sender}. Will update once verified.",
        ]

    msg_label = "msg" if len(messages) == 1 else "msgs"
    verb = "asked about" if is_question else "shared"
    summary = f'#{room_id} ({len(messages)} {msg_label}): {sender} {verb} "{snippet}".'
    return _ParsedCopilotOutput(suggestions=suggestions, summary=summary)


async def suggest_chat_replies(
    payload: ChatSuggestRequest,
    settings: Settings,
) -> ChatSuggestResponse:
    prompt = load_prompt(PROMPT_NAME, PROMPT_VERSION)
    provider = get_provider(settings)

    transcript = "\n".join(f"{msg.sender}: {msg.text}" for msg in payload.messages)
    rendered_user = prompt.render(
        room_id=payload.room_id,
        tone=payload.tone,
        transcript=transcript,
    )

    llm_response = await provider.generate(
        LLMRequest(
            prompt_name=prompt.name,
            prompt_version=prompt.version,
            user=rendered_user,
            json_mode=True,
        )
    )

    prompt_version_tag = f"{prompt.name}@{prompt.version}"
    logger.info(
        "LLM chat suggestion generated",
        extra={
            "provider": llm_response.provider,
            "model": llm_response.model,
            "prompt": prompt_version_tag,
            "input_tokens": llm_response.usage.input_tokens,
            "output_tokens": llm_response.usage.output_tokens,
            "latency_ms": round(llm_response.latency_ms, 2),
            "cost_usd": llm_response.cost_usd,
        },
    )

    if isinstance(provider, FakeProvider):
        parsed = _build_offline_output(payload.room_id, payload.messages, payload.tone)
    else:
        try:
            raw_data = json.loads(llm_response.text)
            parsed = _ParsedCopilotOutput.model_validate(raw_data)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ProviderError("Invalid structured response from AI provider") from exc

    return ChatSuggestResponse(
        suggestions=parsed.suggestions,
        summary=parsed.summary,
        model=llm_response.model,
        prompt_version=prompt_version_tag,
    )
