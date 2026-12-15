"""Guided offline creation of a reusable creator profile."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO

from pydantic import TypeAdapter, ValidationError

from .models import CreatorProfile, Text, Word


def interview(destination: Path, source: TextIO, output: TextIO) -> CreatorProfile | None:
    def ask(question: str) -> str:
        print(question, end=" ", file=output, flush=True)
        line = source.readline()
        if not line:
            raise EOFError
        return line.rstrip("\r\n")

    def choose(question: str, options: tuple[str, ...]) -> str:
        while True:
            answer = ask(question).strip().lower()
            if answer in options:
                return answer
            print("Choose one of the listed options.", file=output)

    print(
        "Audience wording appears in both drafts. Your profile is a readable local file.",
        file=output,
    )
    audience_text = TypeAdapter(Text)
    while True:
        try:
            audience = audience_text.validate_python(ask("Who are your videos for?"))
            break
        except ValidationError:
            print("Enter a nonblank audience without control characters.", file=output)

    print(
        "Friendly opens with ‘Welcome, readers!’ Direct opens with ‘For readers —’.",
        file=output,
    )
    tone = choose("Introduction (friendly/direct)?", ("friendly", "direct"))
    print("Word matches are case-sensitive. Use only letters.", file=output)
    word = TypeAdapter(Word)
    words = {}
    while original := ask("Word to replace (Enter to finish)?"):
        try:
            word.validate_python(original)
        except ValidationError:
            print("Enter one word using letters only.", file=output)
            continue
        if original in words:
            print("Already included. Choose another word.", file=output)
            continue
        while True:
            try:
                words[original] = word.validate_python(ask("Preferred word?"))
                break
            except ValidationError:
                print("Enter one word using letters only.", file=output)

    style = choose("Title style (plain/uppercase)?", ("plain", "uppercase"))
    profile = CreatorProfile(
        audience=audience, tone=tone, preferred_words=words, title_style=style
    )
    print(f"\nAudience  {profile.audience!r}\nTone  {tone}\nTitle style  {style}", file=output)
    print(
        "Word changes ",
        ", ".join(f"{k} → {v}" for k, v in words.items()) or "none",
        file=output,
    )
    print(f"Destination  {str(destination)!r}", file=output)
    if choose("Save this profile (yes/no, Enter cancels)?", ("yes", "no", "")) == "yes":
        return profile
    return None


def save_profile(destination: Path, profile: CreatorProfile) -> None:
    # Close before linking. The context removes the temporary name on exit.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, delete_on_close=False
    ) as temp:
        temp.write(profile.model_dump_json(indent=2) + "\n")
        temp.close()
        os.link(temp.name, destination)


def create_profile(destination: Path, source: TextIO, output: TextIO, error: TextIO) -> int:
    try:
        profile = interview(destination, source, output)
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
        print("Invalid profile input. Use UTF-8 text.", file=error)
        return 2
    except FileExistsError:
        print("Profile destination already exists. Choose a new file.", file=error)
        return 1
    except OSError:
        print(
            "Cannot create profile. Check the folder, permissions and hard link support.",
            file=error,
        )
        return 1
    print("Profile saved.", file=output)
    return 0
