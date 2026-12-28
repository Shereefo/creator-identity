"""Synthetic evaluation contracts and paired comparisons. No generation or I/O."""

from collections import Counter, defaultdict
from hashlib import sha256
from statistics import mean, median
from typing import Annotated, Literal, get_args

from pydantic import Field, model_validator

from .models import Line, Record

Case = Literal["timed", "untimed", "conflict"]
Visit = Literal["first", "repeat"]
Workflow = Literal["creator", "chat"]
PROJECTS = {
    "timed": {"first": "sow", "repeat": "pick"},
    "untimed": {"first": "pots", "repeat": "light"},
    "conflict": {"first": "sauce", "repeat": "salad"},
}
Count = Annotated[int, Field(ge=0, le=10**12)]
ID = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,48}$")]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Synthetic(Record):
    version: int = Field(ge=1, le=1)
    synthetic: bool

    @model_validator(mode="after")
    def synthetic_only(self):
        if not self.synthetic:
            raise ValueError
        return self


class Project(Record):
    project: ID
    image: Line
    notes: Line
    captions: list[Line] | None = None
    starts: list[Count] | None = None
    duration: Count | None = None
    title: Line | None = None
    clarification: Line | None = None


class Scenario(Record):
    voice: Line
    first: Project
    repeat: Project


class Cases(Synthetic):
    cases: dict[Case, Scenario]

    @model_validator(mode="after")
    def complete(self):
        if self.cases.keys() != PROJECTS.keys():
            raise ValueError
        for case, visits in PROJECTS.items():
            for visit, project in visits.items():
                item = getattr(self.cases[case], visit)
                if item.project != project:
                    raise ValueError
                if case == "timed":
                    if (
                        item.starts != [0, 12, 24]
                        or item.duration != 36
                        or len(item.captions or []) != 3
                    ):
                        raise ValueError
                elif any(x is not None for x in (item.starts, item.duration, item.captions)):
                    raise ValueError
                if case == "conflict" and not (item.title and item.clarification):
                    raise ValueError
        return self


class Checks(Synthetic):
    checks: dict[ID, Line]

    @model_validator(mode="after")
    def complete(self):
        if set(self.checks) != {p for v in PROJECTS.values() for p in v.values()}:
            raise ValueError
        return self


class Cost(Record):
    cents: Count
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class Run(Record):
    run: ID
    pair: int = Field(gt=0)
    case: Case
    project: ID
    visit: Visit
    workflow: Workflow
    order: int = Field(ge=1, le=2)
    outcome: Literal["accepted", "abandoned"]
    reason: Line | None = None
    active: Count
    elapsed: Count
    wait: Count
    explanations: Count
    transfers: Count
    corrections: Count
    cost: Cost | None

    @model_validator(mode="after")
    def valid(self):
        if self.project != PROJECTS[self.case][self.visit]:
            raise ValueError
        creator_first = (self.pair % 2 == 1) != (self.visit == "repeat")
        if (self.order == 1) != (creator_first == (self.workflow == "creator")):
            raise ValueError
        if self.active + self.wait > self.elapsed:
            raise ValueError
        if (self.outcome == "abandoned") != bool(self.reason):
            raise ValueError
        return self


class Log(Synthetic):
    runs: list[Run]

    @model_validator(mode="after")
    def unique(self):
        if len({r.run for r in self.runs}) != len(self.runs):
            raise ValueError
        if len({(r.pair, r.visit, r.workflow) for r in self.runs}) != len(self.runs):
            raise ValueError
        pairs = {}
        for r in self.runs:
            if pairs.setdefault(r.pair, r.case) != r.case:
                raise ValueError
        return self

    def accepted(self):
        return {r.run: r for r in self.runs if r.outcome == "accepted"}

    def digest(self):
        return sha256(self.model_dump_json().encode()).hexdigest()


class Key(Synthetic):
    nonce: ID
    log_sha256: Digest
    mapping: dict[ID, ID]

    def packet_id(self):
        # Bind the rating sheet to this particular random assignment and log.
        return sha256(self.model_dump_json().encode()).hexdigest()


class Rating(Record):
    draft: ID
    compromised: bool = False
    unsupported: Count
    timing: Count
    edits: Count
    voice: int = Field(ge=1, le=5)


class Sheet(Synthetic):
    packet: Digest
    ratings: list[Rating]

    def join(self, log: Log, key: Key):
        if key.log_sha256 != log.digest() or self.packet != key.packet_id():
            raise ValueError
        if set(key.mapping.values()) != set(log.accepted()) or len(key.mapping) != len(
            log.accepted()
        ):
            raise ValueError
        joined = {}
        for rating in self.ratings:
            run = key.mapping.get(rating.draft)
            if run is None or run in joined:
                raise ValueError
            joined[run] = rating
        return joined


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def summarize(rows, reviews):
    """Attempt-level totals include abandoned work. Compare only matched outcomes."""
    sides = get_args(Workflow)
    groups = {side: {r.pair: r for r in rows if r.workflow == side} for side in sides}
    left, right = groups.values()
    matched = [
        i
        for i in left.keys() & right.keys()
        if left[i].outcome == right[i].outcome == "accepted"
    ]
    blind = {k: v for k, v in reviews.items() if not v.compromised}
    rated = [i for i in matched if left[i].run in blind and right[i].run in blind]
    lines = [
        "| Workflow | Attempts | Accepted | Abandoned | Unpaired | Unreviewed | Compromised |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for side, group in groups.items():
        accepted = [r.run for r in group.values() if r.outcome == "accepted"]
        missing = sum(k not in reviews for k in accepted)
        compromised = sum(k in reviews and reviews[k].compromised for k in accepted)
        lines.append(
            f"| {side} | {len(group)} | {len(accepted)} | {len(group) - len(accepted)} | "
            f"{len(accepted) - len(matched)} | {missing} | {compromised} |"
        )
    lines.extend(["", "Totals across all attempts (time in seconds, costs in cents)", ""])
    for side, group in groups.items():
        totals = ", ".join(
            f"{field} {sum(getattr(r, field) for r in group.values())}"
            for field in ("elapsed", "wait", "explanations", "transfers", "corrections")
        )
        costs = Counter()
        for r in group.values():
            if r.cost:
                costs[r.cost.currency] += r.cost.cents
        amounts = ", ".join(f"{k} {v}" for k, v in sorted(costs.items())) or "n/a"
        unknown = sum(r.cost is None for r in group.values())
        lines.append(
            f"- {side} (n={len(group)}) {totals}, costs {amounts}, unknown costs {unknown}"
        )
    lines.extend(["", f"Matched accepted pairs — {len(matched)}"])
    if matched:
        a = [left[i].active for i in matched]
        b = [right[i].active for i in matched]
        delta = median(x - y for x, y in zip(a, b, strict=True))
        lines.extend(
            [
                "",
                f"Median active seconds — creator {number(median(a))}, chat {number(median(b))}. "
                f"Median paired difference (creator minus chat) {number(delta)}.",
            ]
        )
    lines.extend(["", f"Matched blind reviews — {len(rated)} pairs", ""])
    if rated:
        scores = []
        for side, group in groups.items():
            ratings = [blind[group[i].run] for i in rated]
            quality = [
                mean(getattr(r, field) for r in ratings)
                for field in ("unsupported", "timing", "edits")
            ]
            quality.append(median(r.voice for r in ratings))
            scores.append(quality)
            lines.append(
                f"- {side} per draft — unsupported {number(quality[0])}, "
                f"timing errors {number(quality[1])}, required edits {number(quality[2])}, "
                f"median voice {number(quality[3])}"
            )
        creator, chat = scores
        flags = [
            label
            for idx, label in enumerate(
                ("unsupported claims", "timing errors", "required edits")
            )
            if creator[idx] > chat[idx]
        ]
        if creator[3] < chat[3]:
            flags.append("voice")
        if flags:
            lines.extend(["", "**Quality regression** — " + ", ".join(flags) + "."])
    if not rated or len(rated) * 2 != len(rows):
        lines.extend(["", "Insufficient evidence for a complete comparison."])
    return lines


def scorecard(log: Log, key: Key, sheet: Sheet):
    reviews = sheet.join(log, key)
    groups = defaultdict(list)
    for run in log.runs:
        groups[run.case, run.visit].append(run)
    lines = [
        "# Synthetic evaluation — simulated trials only",
        "",
        "Arithmetic checks only. No real creator outcomes were measured.",
        "Unpaired counts accepted runs without an accepted counterpart. "
        "Compromised reviews are excluded from quality comparisons.",
        "",
    ]
    for case in PROJECTS:
        for visit in get_args(Visit):
            lines.extend([f"## {case} / {visit}", ""])
            lines.extend(summarize(groups[case, visit], reviews))
            lines.append("")
    return "\n".join(lines)
