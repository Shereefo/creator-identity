"""Render a validated draft without interpreting transcript markup."""

import html
import re

from .models import Draft


def elapsed(seconds: int) -> str:
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    prefix = f"{hours:02d}:" if hours else ""
    return f"{prefix}{minutes:02d}:{seconds:02d}"


def escape_text(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"([\\`*_{}\[\]()#+|~]|!(?=\[))", r"\\\1", text)
    if text.startswith("-"):
        return "\\" + text
    return re.sub(r"^([0-9]+)\.(?= |$)", r"\1\\.", text)


def render_json(draft: Draft) -> str:
    return draft.model_dump_json(indent=2) + "\n"


def render_markdown(draft: Draft) -> str:
    chapters = "\n".join(
        f"- {elapsed(chapter.start_seconds)} {escape_text(chapter.label)}"
        for chapter in draft.chapters
    )
    return (
        f"# {escape_text(draft.title)}\n\n"
        f"{escape_text(draft.description)}\n\n"
        f"## Chapters\n\n{chapters}\n\n"
        f"Generated at {draft.generated_at}\n"
    )
