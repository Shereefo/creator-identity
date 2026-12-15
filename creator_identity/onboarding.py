"""Guided offline creation of a reusable creator profile."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO

from pydantic import TypeAdapter, ValidationError

from .models import Line, PartialProfile, Profile, Word, load_profile

QUESTIONS = {
    "aspiring": "What do you enjoy doing or explaining?",
    "emerging": "What have you enjoyed creating so far, even in private?",
    "established": "What do you want to keep or change about your current voice?",
    "unsure": "What would you like help figuring out first?",
}
DETAILS = (
    "niches",
    "personality_traits",
    "brand_values",
    "writing_preferences",
    "phrases_to_avoid",
)
LINE = TypeAdapter(Line)
WORD = TypeAdapter(Word)


class Interview:
    def __init__(self, source: TextIO, output: TextIO):
        self.source = source
        self.output = output

    def tell(self, message: str):
        print(message, file=self.output)

    def ask(self, question: str) -> str:
        print(question, end=" ", file=self.output, flush=True)
        line = self.source.readline()
        if not line:
            raise EOFError
        return line.rstrip("\r\n")

    def choose(self, question: str, options: tuple[str, ...]) -> str:
        while True:
            answer = self.ask(question).strip().lower()
            if answer in options:
                return answer
            self.tell("Choose one of the listed options.")

    def optional_line(self, question: str) -> str:
        while answer := self.ask(question):
            try:
                return LINE.validate_python(answer)
            except ValidationError:
                self.tell("Enter nonblank text or press Enter to skip.")
        return ""

    def stage(self, data: dict):
        if "stage" in data:
            self.tell(f"Current stage  {data['stage']}")
        stage = self.choose(
            "Where are you in your creative journey?\n"
            "Aspiring / Emerging / Established / Unsure (I'm not sure yet) / Enter to skip",
            (*QUESTIONS, ""),
        )
        if not stage:
            return
        data["stage"] = stage
        answers = data.get("discovery_answers", {})
        if stage in answers:
            self.tell(f"Previous answer  {answers[stage]!r}")
            if (
                self.choose("Replace this answer (yes/no, Enter keeps it)?", ("yes", "no", ""))
                != "yes"
            ):
                return
        answer = self.optional_line(QUESTIONS[stage] + " (Enter to skip)")
        if answer:
            data["discovery_answers"] = answers | {stage: answer}

    def details(self, data: dict):
        self.tell(
            "For your records only. Enter one item per line, then Enter to finish each list."
        )
        for key in DETAILS:
            entries = []
            while value := self.optional_line(key.replace("_", " ").capitalize() + "?"):
                if value.casefold() in {item.casefold() for item in entries}:
                    self.tell("Already included.")
                else:
                    entries.append(value)
            if entries:
                data[key] = entries

    def preferences(self, data: dict):
        self.tell(
            "Press Enter to skip. Audience wording appears in drafts when paired with tone."
        )
        if audience := self.optional_line("Who are your videos for?"):
            data["audience"] = audience
        self.tell("Friendly opens with ‘Welcome, readers!’ Direct opens with ‘For readers —’.")
        if tone := self.choose("Introduction (friendly/direct)?", ("friendly", "direct", "")):
            data["tone"] = tone
        self.tell("Word matches are case-sensitive. Use only letters.")
        words = {}
        while original := self.ask("Word to replace (Enter to finish)?"):
            try:
                WORD.validate_python(original)
            except ValidationError:
                self.tell("Enter one word using letters only.")
                continue
            if original in words:
                self.tell("Already included. Choose another word.")
                continue
            while True:
                try:
                    words[original] = WORD.validate_python(self.ask("Preferred word?"))
                    break
                except ValidationError:
                    self.tell("Enter one word using letters only.")
        if words:
            data["preferred_words"] = words
        if style := self.choose("Title style (plain/uppercase)?", ("plain", "uppercase", "")):
            data["title_style"] = style

    def confirm(self, destination: Path, data: dict) -> bool:
        self.tell("Review your choices. This file stores readable preferences.")
        if len(data) == 1:
            self.tell("No preferences selected. Drafts will use the original transcript rules.")
        for key, value in data.items():
            if key == "schema_version":
                continue
            label = key.replace("_", " ").capitalize()
            if isinstance(value, dict):
                self.tell(label)
                for name, entry in value.items():
                    self.tell(f"  {name} → {entry!r}")
            elif isinstance(value, list):
                self.tell(f"{label}  " + ", ".join(map(repr, value)))
            else:
                self.tell(f"{label}  {value!r}")
        if ("tone" in data) != ("audience" in data):
            self.tell("No greeting will be added until both tone and audience are set.")
        self.tell(f"Destination  {str(destination)!r}")
        return (
            self.choose("Save this profile (yes/no, Enter cancels)?", ("yes", "no", ""))
            == "yes"
        )


def interview(
    destination: Path, source: TextIO, output: TextIO, previous: Profile | None = None
) -> PartialProfile | None:
    ui = Interview(source, output)
    data = {"schema_version": 2}
    if previous is not None:
        data.update(previous.model_dump(exclude_none=True))
    ui.stage(data)
    if previous is None:
        sections = {"identity": ui.details, "preferences": ui.preferences}
        while True:
            choices = ("save", *sections, "stage")
            action = ui.choose(
                "Save and finish (Enter) or choose " + " / ".join(choices[1:]) + "?",
                (*choices, ""),
            )
            if action in ("", "save"):
                break
            if action == "stage":
                ui.stage(data)
            else:
                sections.pop(action)(data)
    profile = PartialProfile.model_validate(data)
    return profile if ui.confirm(destination, data) else None


def save_profile(destination: Path, profile: PartialProfile) -> None:
    # Close before linking. The context removes the temporary name on exit.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, delete_on_close=False
    ) as temp:
        temp.write(profile.model_dump_json(indent=2, exclude_none=True) + "\n")
        temp.close()
        os.link(temp.name, destination)


def create_profile(
    destination: Path,
    source: TextIO,
    output: TextIO,
    error: TextIO,
    previous_path: Path | None = None,
) -> int:
    try:
        previous = load_profile(previous_path.read_bytes()) if previous_path else None
        profile = interview(destination, source, output, previous)
        if profile is None:
            print("Profile creation cancelled.", file=output)
            return 0
        save_profile(destination, profile)
    except KeyboardInterrupt:
        print("Profile creation interrupted.", file=error)
        return 130
    except EOFError:
        print("Input ended before profile confirmation.", file=error)
        return 2
    except (UnicodeError, ValidationError):
        print("Invalid profile input. Check the fields and UTF-8 encoding.", file=error)
        return 2
    except FileExistsError:
        print("Profile destination already exists. Choose a new file.", file=error)
        return 1
    except OSError:
        print(
            "Cannot read or save profile. Check the folder, permissions and hard link support.",
            file=error,
        )
        return 1
    print("Profile saved.", file=output)
    return 0
