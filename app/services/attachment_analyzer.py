"""Attachment categorization, safety inspection, and AI summarization."""

import logging
from pathlib import PurePosixPath

from app.core.config import Settings
from app.prompts import load_prompt
from app.providers import LLMRequest, get_provider
from app.schemas.attachment import (
    AttachmentCategory,
    AttachmentSummarizeRequest,
    AttachmentSummarizeResponse,
)

logger = logging.getLogger(__name__)

_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp", ".ico"}
_ARCHIVE_EXTENSIONS = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar"}
_CODE_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".cs",
    ".rb",
    ".php",
    ".sh",
    ".bash",
    ".zsh",
    ".ps1",
    ".sql",
    ".yaml",
    ".yml",
    ".toml",
    ".html",
    ".css",
    ".json",
}
_DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".rtf",
    ".odt",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",
}

_ARCHIVE_MIMES = {
    "application/zip",
    "application/gzip",
    "application/x-tar",
    "application/x-7z-compressed",
    "application/vnd.rar",
}
_CODE_MIMES = {
    "application/json",
    "application/javascript",
    "text/javascript",
    "text/x-python",
    "text/x-shellscript",
    "application/x-sh",
    "application/x-shellscript",
}
_DOCUMENT_MIMES = {
    "application/pdf",
    "text/plain",
    "text/markdown",
    "text/csv",
    "application/msword",
    "application/rtf",
}

_DANGEROUS_EXTENSIONS = {
    ".exe",
    ".bat",
    ".cmd",
    ".com",
    ".msi",
    ".dll",
    ".scr",
    ".pif",
    ".vbs",
    ".vbe",
    ".js",
    ".jse",
    ".wsf",
    ".wsh",
    ".ps1",
    ".psm1",
    ".sh",
    ".bash",
    ".zsh",
    ".csh",
    ".app",
    ".dmg",
    ".pkg",
    ".deb",
    ".rpm",
    ".jar",
}
_DANGEROUS_MIMES = {
    "application/x-msdownload",
    "application/x-msdos-program",
    "application/x-executable",
    "application/x-sh",
    "application/x-shellscript",
    "text/x-shellscript",
    "application/x-bat",
    "application/x-msi",
    "application/javascript",
    "text/javascript",
    "application/x-apple-diskimage",
    "application/java-archive",
}


def _file_extension(filename: str) -> str:
    return PurePosixPath(filename.strip().lower()).suffix


def categorize_attachment(filename: str, mime_type: str) -> AttachmentCategory:
    ext = _file_extension(filename)
    mime = mime_type.strip().lower().split(";", 1)[0]

    if mime.startswith("image/") or ext in _IMAGE_EXTENSIONS:
        return "image"
    if mime in _ARCHIVE_MIMES or ext in _ARCHIVE_EXTENSIONS:
        return "archive"
    if mime in _CODE_MIMES or ext in _CODE_EXTENSIONS:
        return "code"
    if (
        mime in _DOCUMENT_MIMES
        or mime.startswith("application/vnd.openxmlformats-officedocument.")
        or ext in _DOCUMENT_EXTENSIONS
    ):
        return "document"
    return "other"


def assess_safety(filename: str, mime_type: str) -> str:
    ext = _file_extension(filename)
    mime = mime_type.strip().lower().split(";", 1)[0]
    if ext in _DANGEROUS_EXTENSIONS or mime in _DANGEROUS_MIMES:
        return (
            "Warning: potentially executable or script file type detected; inspect before opening."
        )
    return "No executable or script indicators detected."


async def analyze_attachment(
    payload: AttachmentSummarizeRequest, settings: Settings
) -> AttachmentSummarizeResponse:
    category = categorize_attachment(payload.filename, payload.mime_type)
    safety_note = assess_safety(payload.filename, payload.mime_type)
    prompt = load_prompt("attachment_summary", "v1")
    preview = payload.text_preview.strip() if payload.text_preview else ""
    rendered_user = prompt.render(
        filename=payload.filename,
        mime_type=payload.mime_type,
        size_bytes=str(payload.size_bytes),
        category=category,
        safety_note=safety_note,
        text_preview=preview or "(no text preview provided)",
    )

    provider = get_provider(settings)
    llm_res = await provider.generate(
        LLMRequest(
            prompt_name=prompt.name,
            prompt_version=prompt.version,
            user=rendered_user,
        )
    )

    logger.info(
        "attachment_analyzed",
        extra={
            "prompt": f"{prompt.name}@{prompt.version}",
            "model": llm_res.model,
            "provider": llm_res.provider,
            "input_tokens": llm_res.usage.input_tokens,
            "output_tokens": llm_res.usage.output_tokens,
            "total_tokens": llm_res.usage.total_tokens,
            "cost_usd": llm_res.cost_usd,
            "latency_ms": round(llm_res.latency_ms, 2),
        },
    )

    if provider.name == "fake":
        if preview:
            compact = " ".join(preview.split())
            excerpt = compact[:140] + ("..." if len(compact) > 140 else "")
            summary = (
                f"{category.capitalize()} attachment '{payload.filename}' "
                f"({payload.size_bytes} bytes, {payload.mime_type}): {excerpt}"
            )
        else:
            summary = (
                f"{category.capitalize()} attachment '{payload.filename}' "
                f"({payload.size_bytes} bytes, {payload.mime_type}) ready for preview."
            )
    else:
        summary = llm_res.text.strip()

    return AttachmentSummarizeResponse(
        filename=payload.filename,
        category=category,
        summary=summary,
        safety_note=safety_note,
        model=llm_res.model,
        prompt_version=prompt.version,
    )
