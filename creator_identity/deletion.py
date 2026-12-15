"""Confirm deletion of a single validated local record."""

import os
import stat
from pathlib import Path

from .discovery import Collection
from .local import Prompts
from .models import load_profile


def version(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def delete_record(ui: Prompts, kind: str, path: Path) -> None:
    # Pin the parent and target through confirmation. Reject links and special
    # files before reading, even if the directory entry changes during open.
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        original = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        if not stat.S_ISREG(original.st_mode):
            raise OSError
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as handle:
            if version(os.fstat(fd)) != version(original):
                raise OSError
            data = handle.read()
            if kind == "profile":
                load_profile(data)
            else:
                Collection.model_validate_json(data)
            ui.tell(f"Permanently delete this {kind} file? {str(path.absolute())!r}")
            ui.tell("This removes only this file. Other copies and drafts will remain.")
            if ui.ask("Type delete to confirm (anything else cancels):") != "delete":
                ui.tell("Deletion cancelled.")
                return
            if version(path.lstat()) != version(original) or version(
                os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            ) != version(original):
                ui.tell("Target changed. Deletion cancelled.")
                raise OSError
            os.unlink(path.name, dir_fd=parent)
    finally:
        os.close(parent)
    ui.tell("File deleted.")
