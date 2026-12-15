"""Collect creator-selected material independently of drafting."""

from pathlib import Path
from typing import Literal, TextIO, get_args

from pydantic import Field, ValidationError, model_validator

from .local import Prompts, save_record
from .models import Line, Record, Stage, Text

Category = Literal["interest", "skill", "aspiration", "idea", "caption", "title", "description"]
Purpose = Literal["identity_discovery", "writing_style"]
STARTERS = {
    "aspiring": "What interests or skills would you enjoy sharing?",
    "emerging": "Which idea or caption reflects what you enjoy creating?",
    "established": "Which previous title or description captures your voice?",
    "unsure": "What activity would you like to explore?",
}


class Entry(Record):
    category: Category
    content: Text
    source: Line
    purpose: Purpose

    def key(self) -> tuple[str, str, str]:
        return self.category, self.purpose, " ".join(self.content.split()).casefold()


class Collection(Record):
    schema_version: int = Field(ge=1, le=1)
    entries: list[Entry] = Field(min_length=1)

    @model_validator(mode="after")
    def check_duplicates(self):
        if len({entry.key() for entry in self.entries}) != len(self.entries):
            raise ValueError("Duplicate discovery entry.")
        return self


def read_local(path: Path) -> bytes:
    if not path.is_file():
        raise OSError
    return path.read_bytes()


def inventory(collection: Collection, ui: Prompts) -> None:
    for purpose in get_args(Purpose):
        for category in get_args(Category):
            group = [
                (number, e)
                for number, e in enumerate(collection.entries, 1)
                if (e.purpose, e.category) == (purpose, category)
            ]
            if group:
                ui.tell(f"{purpose.replace('_', ' ').title()} / {category} ({len(group)})")
                for number, entry in group:
                    ui.tell(f"  [{number}] Source  {entry.source!r}")
                    for line in entry.content.splitlines():
                        ui.tell(f"    {line!r}")


def read_content(ui: Prompts) -> str:
    mode = ui.choose("Input (type/paste/file, Enter to type)?", ("type", "paste", "file", ""))
    if mode == "file":
        path = Path(ui.ask("Local UTF-8 text file path?"))
        return read_local(path).decode("utf-8-sig")
    if mode == "paste":
        ui.tell("Paste text. End with a period alone on a line.")
        lines = []
        while (line := ui.ask("")) != ".":
            lines.append(line)
        return "\n".join(lines)
    return ui.ask("Text?")


def interview(ui: Prompts, existing: list[Entry]) -> Collection | None:
    entries = existing.copy()
    keys = {e.key() for e in existing}
    categories = get_args(Category)
    while True:
        choice = ui.choose(
            "Category (" + "/".join(categories) + ", Enter to finish)?", (*categories, "")
        )
        if not choice:
            break
        content = read_content(ui)
        label = ui.ask("Source label (e.g. personal notes or previous video)?")
        use = ui.choose("Use for discovery or style?", ("discovery", "style"))
        try:
            entry = Entry(
                category=choice,
                content=content,
                source=label,
                purpose="writing_style" if use == "style" else "identity_discovery",
            )
        except ValidationError:
            ui.tell(
                "Enter nonblank text and a source label without control characters. Try again."
            )
            continue
        if entry.key() in keys:
            ui.tell("Already included for this category and purpose. Choose another entry.")
            continue
        entries.append(entry)
        keys.add(entry.key())
        ui.tell(f"Added {choice}. Review the collection after saving.")
    if len(entries) == len(existing):
        return None
    return Collection(schema_version=1, entries=entries)


def collect(
    ui: Prompts,
    error: TextIO,
    *,
    destination: Path | None = None,
    source: Path | None = None,
    stage: Stage | None = None,
) -> int:
    """Review when only a source is supplied. Onboarding requests a path interactively."""
    try:
        existing = Collection.model_validate_json(read_local(source)) if source else None
        if existing and destination is None:
            inventory(existing, ui)
            return 0
        ui.tell(
            "Discovery saves readable text separately from your profile. Keep it outside the checkout."
        )
        if destination is None:
            path = ui.ask("New discovery file path (Enter to skip)?")
            if not path.strip():
                ui.tell("Discovery skipped.")
                return 0
            destination = Path(path)
        if stage:
            ui.tell(STARTERS[stage])
        collection = interview(ui, existing.entries if existing else [])
        if collection is None:
            ui.tell("No new entries. No file saved.")
            return 0
        count = len(collection.entries)
        noun = "entry" if count == 1 else "entries"
        ui.tell(f"Save {count} {noun} to {str(destination)!r}?")
        if ui.choose("Confirm (yes/no, Enter cancels)?", ("yes", "no", "")) != "yes":
            ui.tell("Discovery cancelled.")
            return 0
        save_record(destination, collection)
        ui.tell("Discovery collection saved.")
        return 0
    except KeyboardInterrupt:
        print("Discovery interrupted.", file=error)
        return 130
    except EOFError:
        print("Discovery input ended unexpectedly.", file=error)
        return 2
    except ValueError:
        print("Invalid discovery data. Check the UTF-8 text and collection format.", file=error)
        return 2
    except FileExistsError:
        print("Destination already exists. Choose a new file.", file=error)
        return 1
    except OSError:
        print("Cannot read or save discovery data. Check files and permissions.", file=error)
        return 1


def remove_entries(ui: Prompts, source: Path, destination: Path) -> None:
    collection = Collection.model_validate_json(read_local(source))
    inventory(collection, ui)
    numbers = {str(n) for n in range(1, len(collection.entries) + 1)}
    while True:
        selection = ui.ask(
            "Entry numbers to remove, separated by spaces (Enter cancels)?"
        ).split()
        if not selection:
            ui.tell("Removal cancelled.")
            return
        if numbers.issuperset(selection):
            break
        ui.tell("Choose numbers shown in the inventory.")
    excluded = {int(item) for item in selection}
    kept = [
        entry for number, entry in enumerate(collection.entries, 1) if number not in excluded
    ]
    if not kept:
        ui.tell("No entries would remain. Use discovery delete to delete the whole file.")
        return
    filtered = Collection(schema_version=1, entries=kept)
    ui.tell(f"Keep {len(kept)} entries in {str(destination)!r}.")
    ui.tell("The original and earlier copies still contain the removed entries.")
    if ui.choose("Save this copy (yes/no, Enter cancels)?", ("yes", "no", "")) == "yes":
        save_record(destination, filtered)
        ui.tell("Discovery copy saved.")
    else:
        ui.tell("Removal cancelled.")
