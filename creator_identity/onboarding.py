"""Guided offline creation of a reusable creator profile."""

from pathlib import Path
from typing import TextIO

from pydantic import TypeAdapter, ValidationError

from .discovery import collect
from .local import Prompts, save_record
from .models import PartialProfile, Profile, Word, load_profile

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
PREFERENCES = ("audience", "tone", "preferred_words", "title_style")
WORD = TypeAdapter(Word)


class Interview(Prompts):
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
            if entries := self.entries(key):
                data[key] = entries

    def entries(self, key: str) -> list[str]:
        entries = []
        while value := self.optional_line(key.replace("_", " ").capitalize() + "?"):
            if value.casefold() in {item.casefold() for item in entries}:
                self.tell("Already included.")
            else:
                entries.append(value)
        return entries

    def preferences(self, data: dict):
        self.tell(
            "Press Enter to skip. Audience wording appears in drafts when paired with tone."
        )
        for key in PREFERENCES:
            if value := self.preference(key):
                data[key] = value

    def preference(self, key: str) -> str | dict[str, str]:
        if key == "audience":
            return self.optional_line("Who are your videos for?")
        if key == "tone":
            self.tell(
                "Friendly opens with ‘Welcome, readers!’ Direct opens with ‘For readers —’."
            )
            return self.choose("Introduction (friendly/direct)?", ("friendly", "direct", ""))
        if key == "title_style":
            return self.choose("Title style (plain/uppercase)?", ("plain", "uppercase", ""))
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
        return words

    def review(self, data: dict):
        self.tell(f"Stage  {data.get('stage', 'Not set')}")
        for title, fields in (
            ("Identity", DETAILS),
            ("Discovery answers by stage", ("discovery_answers",)),
            ("Draft preferences", PREFERENCES),
        ):
            self.tell(title)
            if not any(key in data for key in fields):
                self.tell("  Not set")
            for key in fields:
                if key not in data:
                    continue
                value = data[key]
                label = key.replace("_", " ").capitalize()
                if isinstance(value, dict):
                    if key != "discovery_answers":
                        self.tell(f"  {label}")
                    if not value:
                        self.tell("    None")
                    for name, entry in value.items():
                        self.tell(f"    {name} → {entry!r}")
                elif isinstance(value, list):
                    self.tell(f"  {label}  " + (", ".join(map(repr, value)) or "None"))
                else:
                    self.tell(f"  {label}  {value!r}")
        if ("tone" in data) != ("audience" in data):
            self.tell("No greeting will be added until both tone and audience are set.")

    def edit(self, previous: Profile, destination: Path):
        data = {"schema_version": 2, **previous.model_dump(exclude_none=True)}
        self.review(data)
        fields = ("stage", "answer", *DETAILS, *PREFERENCES)
        self.tell("Choose a field to replace or clear. Other fields stay unchanged.")
        self.tell(" / ".join(fields))
        while key := self.choose("Field (Enter to finish)?", (*fields, "")):
            if key == "answer":
                stage = self.choose(
                    "Answer for " + " / ".join(QUESTIONS) + "?", tuple(QUESTIONS)
                )
            action = self.choose("Replace / clear / Enter to keep?", ("replace", "clear", ""))
            if not action:
                continue
            if key == "answer":
                answers = data.get("discovery_answers", {})
                if action == "clear":
                    answers.pop(stage, None)
                elif answer := self.optional_line(QUESTIONS[stage]):
                    answers[stage] = answer
                if answers:
                    data["discovery_answers"] = answers
                else:
                    data.pop("discovery_answers", None)
            elif action == "clear":
                data.pop(key, None)
            elif key == "stage":
                self.stage(data)
            elif key in DETAILS:
                self.tell("Replace the list, one item per line. Enter finishes.")
                if entries := self.entries(key):
                    data[key] = entries
            else:
                if key == "preferred_words":
                    self.tell("Enter the complete replacement list of word pairs.")
                if value := self.preference(key):
                    data[key] = value
        profile = PartialProfile.model_validate(data)
        self.tell("Earlier copies retain their original contents.")
        if self.confirm(destination, data):
            save_record(destination, profile)
            self.tell("Profile copy saved.")
        else:
            self.tell("Profile edit cancelled.")

    def confirm(self, destination: Path, data: dict) -> bool:
        self.tell("Review your choices. This file stores readable preferences.")
        if len(data) == 1:
            self.tell("No preferences selected. Drafts will use the original transcript rules.")
        self.review(data)
        self.tell(f"Destination  {str(destination)!r}")
        return (
            self.choose("Save this profile (yes/no, Enter cancels)?", ("yes", "no", ""))
            == "yes"
        )


def interview(
    destination: Path, source: TextIO, output: TextIO, previous: Profile | None = None
) -> tuple[PartialProfile | None, bool]:
    ui = Interview(source, output)
    data = {"schema_version": 2}
    if previous is not None:
        data.update(previous.model_dump(exclude_none=True))
    ui.stage(data)
    discovery = False
    if previous is None:
        ui.tell(
            "Choose discovery to save ideas or writing samples separately after your profile."
        )
        sections = {"identity": ui.details, "preferences": ui.preferences}
        while True:
            choices = ("save", *sections, "stage", "discovery")
            action = ui.choose(
                "Save and finish (Enter) or choose " + " / ".join(choices[1:]) + "?",
                (*choices, ""),
            )
            if action in ("", "save"):
                break
            if action == "discovery":
                discovery = True
                break
            if action == "stage":
                ui.stage(data)
            else:
                sections.pop(action)(data)
    profile = PartialProfile.model_validate(data)
    return (profile if ui.confirm(destination, data) else None), discovery


def create_profile(
    destination: Path,
    source: TextIO,
    output: TextIO,
    error: TextIO,
    previous_path: Path | None = None,
) -> int:
    try:
        previous = load_profile(previous_path.read_bytes()) if previous_path else None
        profile, discovery = interview(destination, source, output, previous)
        if profile is None:
            print("Profile creation cancelled.", file=output)
            return 0
        save_record(destination, profile)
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
    if discovery:
        return collect(Prompts(source, output), error, stage=profile.stage)
    return 0
