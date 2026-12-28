"""Shared terminal prompts and private, no-overwrite JSON saves."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO

from pydantic import TypeAdapter, ValidationError

from .models import Line, Record

LINE = TypeAdapter(Line)


class Prompts:
    def __init__(self, source: TextIO, output: TextIO):
        self.source = source
        self.output = output

    def tell(self, message: str):
        print(message, file=self.output)

    def ask(self, question: str) -> str:
        if question:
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


def save_record(destination: Path, record: Record) -> None:
    save_text(destination, record.model_dump_json(indent=2, exclude_none=True) + "\n")


def save_text(destination: Path, text: str) -> None:
    # Close before linking. The context removes the temporary name on exit.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, delete_on_close=False
    ) as temp:
        temp.write(text)
        temp.close()
        os.link(temp.name, destination)
