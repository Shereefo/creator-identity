"""Offline discovery from a creator-selected, self-contained evidence snapshot."""

import re
from collections import defaultdict
from hashlib import sha256
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .discovery import Entry
from .evidence import (
    STOP_WORDS,
    Conflict,
    Context,
    Extraction,
    Input,
    Observation,
    Positive,
    normalized,
)
from .models import Line, Record, Stage


class Answer(Record):
    kind: Literal["answer"] = "answer"
    stage: Stage
    text: Line

    @property
    def key(self):
        return f"A-{self.stage}"


class Sample(Entry):
    kind: Literal["entry"] = "entry"
    number: Positive

    @property
    def key(self):
        return f"E{self.number}"


class Evidence(Input):
    kind: Literal["evidence"] = "evidence"
    observations: list[Observation]
    warnings: list[Extraction]

    @property
    def key(self):
        return f"S{self.slot}"

    @model_validator(mode="after")
    def permitted(self):
        if self.use not in ("discovery", "both"):
            raise ValueError
        for item in self.observations:
            loc = item.locator
            if isinstance(loc, Context) or loc.slot != self.slot:
                raise ValueError
            categories = {
                "note": "text",
                "caption": "captions",
                "speech": "video",
                "ocr": "image" if getattr(loc, "frame_ms", None) is None else "video",
            }
            if self.category != categories[loc.origin]:
                raise ValueError
        if any(w.slot != self.slot or w.status == "ok" for w in self.warnings):
            raise ValueError
        return self


Source = Annotated[Answer | Sample | Evidence, Field(discriminator="kind")]


class Selection(Record):
    sources: list[Source]
    conflicts: list[Conflict]

    @model_validator(mode="after")
    def references(self):
        if len({s.key for s in self.sources}) != len(self.sources):
            raise ValueError
        media = [s for s in self.sources if isinstance(s, Evidence)]
        if len({s.sha256 for s in media}) != len(media):
            raise ValueError
        ids = [o.id for s in media for o in s.observations]
        valid = set(ids)
        if len(ids) != len(valid) or any(
            not valid.issuperset(c.alternatives) for c in self.conflicts
        ):
            raise ValueError
        return self


def subset(sources: list[Source], conflicts: list[Conflict], keep: set[str]) -> Selection:
    retained = [s for s in sources if s.key in keep]
    ids = {o.id for s in retained if isinstance(s, Evidence) for o in s.observations}
    remaining = []
    for c in conflicts:
        refs = [i for i in c.alternatives if i in ids]
        if len(refs) == len(c.alternatives):
            remaining.append(c)
        elif len(refs) >= 2:
            # A resolution may mention removed evidence. Reopen the smaller group.
            remaining.append(Conflict(field="remaining alternatives", alternatives=refs))
    return Selection(sources=retained, conflicts=remaining)


class Citation(Record):
    source: Line
    number: Positive  # line for an entry/answer, observation ID for evidence


Kind = Literal["niche", "audience", "voice"]
Identifier = Annotated[str, Field(pattern=r"^[0-9a-f]{16}$")]


class Suggestion(Record):
    id: Identifier
    kind: Kind
    text: Line
    reason: Line
    citations: list[Citation] = Field(min_length=1)
    distinct_sources: Positive


class Decision(Record):
    suggestion: Identifier
    choice: Literal["accept", "refine", "reject", "defer"]
    refinement: Line | None = None

    @model_validator(mode="after")
    def check_refinement(self):
        if (self.choice == "refine") != (self.refinement is not None):
            raise ValueError
        return self


class History(Record):
    kind: Kind
    decision: Decision


# Keep a creator's wording. Only extract audiences named explicitly in a phrase.
AUDIENCE = re.compile(r"\b(?:for|audience\s*:)\s+([^.,;!?\n]+)", re.I)
# "For winter" and "for five minutes" do not identify an audience.
GROUP = re.compile(
    r"\b(?:people|anyone|everyone|kids|children|families|beginners|learners|"
    r"renters|students|teachers|gardeners|creators|parents|viewers|readers|"
    r"homeowners|cooks|artists|developers|professionals|fans|newcomers|"
    r"gamers|travelers|adults|teens|seniors|hobbyists|designers|owners|"
    r"entrepreneurs|musicians|photographers|writers|workers|makers|experts)\b",
    re.I,
)
INTRO = re.compile(r"^(?:i (?:enjoy|love|like|want to)|idea:|interest:|topic:)\s+", re.I)
FILLER = STOP_WORDS | set(
    "my i we you your our how what why when where from like love enjoy want about ideas idea video videos have can".split()
)


def terms(text):
    return {
        w for w in normalized(text).split() if len(w) > 2 and w not in FILLER and w.isalpha()
    }


def passages(selection):
    blocked = {i for c in selection.conflicts for i in c.alternatives if i != c.selected}
    for source in selection.sources:
        if isinstance(source, Evidence):
            for obs in source.observations:
                if obs.id not in blocked:
                    yield source, obs.id, obs.text
        elif isinstance(source, Answer):
            yield source, 1, source.text
        else:
            for n, line in enumerate(source.content.splitlines(), 1):
                if line.strip():
                    yield source, n, line.strip()


def suggest(selection: Selection) -> list[Suggestion]:
    candidates = {}
    support = defaultdict(dict)
    topics = defaultdict(dict)
    fingerprints = {}
    opened = set()

    def add(kind, text, reason, ref):
        key = (kind, normalized(text))
        if key[1]:
            candidates.setdefault(key, (text, reason))
            support[key][ref] = None

    for source in selection.sources:
        if isinstance(source, Evidence):
            fingerprints[source.key] = ("file", source.sha256)
        else:
            text = source.text if isinstance(source, Answer) else source.content
            fingerprints[source.key] = ("text", normalized(text))
    for source, n, line in passages(selection):
        ref = (source.key, n)
        if isinstance(source, Sample) and source.purpose == "writing_style":
            if source.key not in opened:
                opened.add(source.key)
                if re.match(r"^[^.!?]*\?", line):
                    add(
                        "voice",
                        "Open with a question",
                        "The sample begins with a question.",
                        ref,
                    )
                elif re.match(r"^(?:step )?1[.): ]", line, re.I):
                    add(
                        "voice",
                        "Use numbered steps",
                        "The sample opens with a numbered step.",
                        ref,
                    )
                elif len(line.split()) <= 8:
                    add(
                        "voice",
                        "Try a brief opening",
                        "The first line has at most eight words.",
                        ref,
                    )
            continue
        phrase = re.split(r"[.!?;\n]", line, maxsplit=1)[0].strip()
        audience = AUDIENCE.search(phrase)
        if audience:
            name = audience[1].strip()
            if terms(name) and (
                audience[0].lower().startswith("audience") or GROUP.search(name)
            ):
                add("audience", name, "The passage names a possible audience.", ref)
                phrase = phrase[: audience.start()].strip()
        phrase = INTRO.sub("", phrase).strip(" ,:-")
        words = terms(phrase)
        for word in words:
            topics[word].setdefault(source.key, ref)
        if len(words) >= 2 and len(phrase) <= 120:
            add("niche", phrase, "Explore this phrase from the selected material.", ref)

    def count(refs):
        return len({fingerprints[k] for k, _ in refs})

    # Connect phrases by shared topic without counting extra frames as new files.
    covered = set()
    shared = defaultdict(list)
    for key, (text, _) in candidates.items():
        if key[0] == "niche":
            for word in sorted(terms(text)):
                covered.add(word)
                if count(topics[word].values()) >= 2:
                    shared[key].append(word)
                    support[key].update(dict.fromkeys(topics[word].values()))
    for word, by_source in sorted(topics.items()):
        refs = by_source.values()
        if word not in covered and count(refs) >= 2:
            for ref in refs:
                add("niche", word, "The same topic appears in distinct sources.", ref)

    result = []
    for key, (text, reason) in candidates.items():
        refs = support[key]
        if shared[key]:
            reason = "Related sources share these words — " + ", ".join(shared[key]) + "."
        identifier = sha256("\n".join(key).encode()).hexdigest()[:16]
        result.append(
            Suggestion(
                id=identifier,
                kind=key[0],
                text=text,
                reason=reason,
                citations=[Citation(source=k, number=n) for k, n in refs],
                distinct_sources=count(refs),
            )
        )
    return result


class Recommendations(Record):
    schema_version: int = Field(ge=1, le=1)
    selection: Selection
    suggestions: list[Suggestion]
    decisions: list[Decision]
    history: list[History]

    @model_validator(mode="after")
    def validate_support(self):
        ids = {s.id for s in self.suggestions}
        choices = {d.suggestion for d in self.decisions}
        if (
            len(ids) != len(self.suggestions)
            or len(choices) != len(self.decisions)
            or not choices <= ids
            or suggest(self.selection) != self.suggestions
        ):
            raise ValueError
        return self


def build(selection: Selection, previous: Recommendations | None = None):
    suggestions = suggest(selection)
    decisions = []
    history = []
    if previous:
        history = previous.history.copy()
        old = {s.id: s for s in previous.suggestions}
        current = {s.id: s for s in suggestions}
        for d in previous.decisions:
            original = old[d.suggestion]
            if current.get(d.suggestion) == original:
                decisions.append(d)
            else:
                # Keep the creator's words, never copy a removed source's wording.
                history.append(History(kind=original.kind, decision=d))
    return Recommendations(
        schema_version=1,
        selection=selection,
        suggestions=suggestions,
        decisions=decisions,
        history=history,
    )
