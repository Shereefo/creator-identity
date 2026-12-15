"""Local draft provenance. Only command arguments can select files to read."""

import os
import stat
from hashlib import sha256
from pathlib import Path

from pydantic import Field, field_validator

from .local import Prompts
from .models import Record

REFERENCE = "profile-reference.json"


class ProfileIdentity(Record):
    filename: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("filename")
    @classmethod
    def basename_only(cls, value: str) -> str:
        if value in (".", "..") or "/" in value or "\\" in value or not value.isprintable():
            raise ValueError("Expected a printable filename.")
        return value


class ProfileReference(Record):
    schema_version: int = Field(ge=1, le=1)
    profile: ProfileIdentity | None


def show_reference(ui: Prompts, directory: Path, check: Path | None) -> None:
    path = directory / REFERENCE
    # A draft folder can be supplied by someone else. Never follow a link
    # in place of its reference, even if the entry changes during review.
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            raise OSError
    except FileNotFoundError:
        if not all((directory / f).is_file() for f in ("draft.json", "draft.md")):
            raise
        ui.tell("Profile unknown. This draft has no saved reference.")
        return
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError
        profile = ProfileReference.model_validate_json(handle.read()).profile
    if profile is None:
        ui.tell("No profile was used.")
        return
    ui.tell(f"Profile filename  {profile.filename!r}")
    ui.tell(f"SHA-256  {profile.sha256}")
    if check is not None:
        if not check.is_file():
            raise OSError
        if sha256(check.read_bytes()).hexdigest() == profile.sha256:
            ui.tell("The supplied file matches the original profile bytes.")
        else:
            ui.tell("The supplied file differs from the original profile bytes.")
