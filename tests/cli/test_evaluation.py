"""Synthetic operator and reviewer flows. No external model or media tools."""

import json
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from creator_identity.cli import main

KIT = Path(__file__).resolve().parents[2] / "examples/evaluation"
RUNS = KIT / "runs.json"
CASES = KIT / "cases.json"
CHECKS = KIT / "checks.json"
INPUTS = ["--cases", CASES, "--checks", CHECKS]
TEXTS = {1: "sow-a", 3: "sow-a", 4: "sow-b", 5: "pick-a", 6: "pick-b", 7: "pick-c", 8: "pick-d"}


def load(path):
    return json.loads(path.read_text())


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.packet = self.root / "private"
        self.report = self.root / "report.md"
        self.key = self.packet / "operator.json"
        self.review = self.packet / "review.json"
        self.sheet = self.packet / "ratings.json"
        self.drafts = []
        for n, name in TEXTS.items():
            self.drafts += ["--draft", f"r{n}", KIT / f"{name}.txt"]
        self.prepare = ["prepare", RUNS, *INPUTS, "--out", self.packet, *self.drafts]

    def write(self, data, name="test.json"):
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def cli(self, args, code=0):
        out, err = StringIO(), StringIO()
        with (
            patch("sys.stdout", out),
            patch("sys.stderr", err),
            patch("socket.socket") as network,
            patch("subprocess.Popen") as child,
        ):
            result = main(["evaluate", *map(str, args)])
        self.assertEqual(result, code, err.getvalue())
        network.assert_not_called()
        child.assert_not_called()
        self.assertNotIn("PRIVATE", out.getvalue() + err.getvalue())
        return out.getvalue()

    def rate(self):
        sheet = load(self.sheet)
        copies = {d["draft"]: d["text"] for d in load(self.review)["drafts"]}
        for row in sheet["ratings"]:
            bad = int("doubles" in copies[row["draft"]])
            row.update(unsupported=bad, timing=0, voice=4 - bad, edits=bad)
        sheet["ratings"].reverse()
        return sheet

    def score(self, sheet, code=0, log=RUNS, key=None):
        self.cli(
            [
                "score",
                log,
                "--key",
                key or self.key,
                "--ratings",
                self.write(sheet, "filled.json"),
                "--out",
                self.report,
            ],
            code,
        )
        if not code:
            return self.report.read_text()
        self.assertFalse(self.report.exists())

    def test_all_projects_have_paired_inputs_and_checks(self):
        cases = load(CASES)["cases"]
        checks = load(CHECKS)["checks"]
        runs = []
        for n, (case, scenario) in enumerate(cases.items(), 1):
            self.assertNotEqual(scenario["first"]["notes"], scenario["repeat"]["notes"])
            for visit in ("first", "repeat"):
                project = scenario[visit]["project"]
                self.assertIn(project, checks)
                for side in ("creator", "chat"):
                    row = load(RUNS)["runs"][0]
                    first = (n % 2 == 1) != (visit == "repeat")
                    row.update(
                        run=f"trial{len(runs)}",
                        pair=n,
                        case=case,
                        project=project,
                        visit=visit,
                        workflow=side,
                        order=1 if (side == "creator") == first else 2,
                    )
                    runs.append(row)
        log = self.write(dict(version=1, synthetic=True, runs=runs))
        drafts = []
        for row in runs:
            drafts += ["--draft", row["run"], KIT / "sow-a.txt"]
        self.cli(["prepare", log, *INPUTS, "--out", self.packet, *drafts])
        copies = load(self.review)["drafts"]
        for scenario in cases.values():
            for visit in ("first", "repeat"):
                project = scenario[visit]
                pair = [d for d in copies if d["evidence"] == project]
                self.assertEqual(len(pair), 2)
                for draft in pair:
                    self.assertEqual(draft["voice"], scenario["voice"])
                    self.assertEqual(draft["checks"], checks[project["project"]])

    def test_validate_assets_and_versions(self):
        self.assertIn("8 attempts", self.cli(["validate", RUNS, *INPUTS]))
        self.cli(["validate", KIT / "template.json", *INPUTS])
        for key, value in (("image", ""), ("duration", 36), ("starts", [0])):
            cases = load(CASES)
            cases["cases"]["untimed"]["repeat"][key] = value
            self.cli(["validate", RUNS, "--cases", self.write(cases), "--checks", CHECKS], 2)
        for index, path in ((1, CASES), (3, CHECKS)):
            opts = INPUTS.copy()
            opts[index] = self.write(dict(load(path), version=2))
            self.cli(["validate", RUNS, *opts], 2)
        self.cli(["validate", RUNS, "--cases", self.root / "absent", "--checks", CHECKS], 1)

    def test_invalid_attempts(self):
        for changes in [
            dict(pair=0),
            dict(wait=30),
            dict(order=2),
            dict(project="pick"),
            dict(active=-1),
            dict(transfers=True),
            dict(cost=dict(currency="USD", cents=float("inf"))),
            dict(outcome="abandoned"),
            dict(reason="PRIVATE"),
            dict(run="r2"),
        ]:
            data = load(RUNS)
            data["runs"][0].update(changes)
            self.cli(["validate", self.write(data), *INPUTS], 2)
        data = load(RUNS)
        data["runs"].append(dict(data["runs"][0], run="different"))
        self.cli(["validate", self.write(data), *INPUTS], 2)
        self.cli(["validate", self.write(dict(load(RUNS), synthetic=False)), *INPUTS], 2)

    def test_score_and_blinding_in_either_order(self):
        for reverse in (True, False):
            with patch(
                "secrets.SystemRandom.shuffle",
                side_effect=list.reverse if reverse else lambda rows: None,
            ):
                self.cli(self.prepare)
            self.assertEqual(self.packet.stat().st_mode & 0o777, 0o700)
            for p in self.packet.iterdir():
                self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            for phrase in [
                '"workflow"',
                '"order"',
                '"run"',
                '"active"',
                '"cost"',
                '"creator"',
                '"chat"',
                "pick-a.txt",
                '"r1"',
                '"mapping"',
            ]:
                self.assertNotIn(phrase, self.review.read_text() + self.sheet.read_text())
            first = load(self.review)["drafts"][0]
            self.assertEqual(
                first["text"], (KIT / ("pick-d.txt" if reverse else "sow-a.txt")).read_text()
            )
            report = self.score(self.rate())
            for expected in [
                "Synthetic evaluation",
                "creator 120, chat 140",
                "minus chat) -20.",
                "creator 175, chat 200",
                "unsupported 0.5",
                "**Quality regression**",
                "median voice 3.5",
                "| chat | 2 | 1 | 1 | 0 | 0 | 0 |",
                "| creator | 2 | 2 | 0 | 1 | 0 | 0 |",
                "unknown costs 1",
                "Insufficient evidence",
            ]:
                self.assertIn(expected, report)
            self.packet = self.root / "second"
            self.review = self.packet / "review.json"
            self.sheet = self.packet / "ratings.json"
            self.key = self.packet / "operator.json"
            self.prepare[7] = self.packet
            self.report = self.root / "second.md"

    def test_missing_review_compromised_and_mixed_currency(self):
        data = load(RUNS)
        data["runs"][7]["cost"] = dict(cents=5, currency="EUR")
        self.prepare[1] = self.write(data)
        self.cli(self.prepare)
        sheet = self.rate()
        ids = {run: draft for draft, run in load(self.key)["mapping"].items()}
        sheet["ratings"] = [r for r in sheet["ratings"] if r["draft"] != ids["r5"]]
        for rating in sheet["ratings"]:
            if rating["draft"] == ids["r8"]:
                rating["compromised"] = True
        report = self.score(sheet, log=self.prepare[1]).split("## timed / repeat")[1]
        self.assertIn("EUR 5, USD 3", report)
        self.assertIn("| creator | 2 | 2 | 0 | 0 | 1 | 0 |", report)
        self.assertIn("| chat | 2 | 2 | 0 | 0 | 0 | 1 |", report)
        self.assertIn("Matched blind reviews — 0", report)
        self.assertNotIn("median voice", report)

    def test_empty_reviews_all_abandoned(self):
        log = load(RUNS)
        log["runs"] = [log["runs"][1]]
        path = self.write(log)
        self.cli(["prepare", path, *INPUTS, "--out", self.packet])
        result = self.score(load(self.sheet), log=path)
        self.assertIn("| chat | 1 | 0 | 1", result)
        self.assertNotIn("Median active", result)
        self.assertEqual(result.count("Insufficient evidence"), 6)

    def test_reject_bad_joins(self):
        self.cli(self.prepare)
        for change in [dict(draft="UNKNOWN"), dict(voice=6), dict(voice=0), dict(edits=-1)]:
            data = self.rate()
            data["ratings"][0].update(change)
            self.score(data, 2)
        data = self.rate()
        data["ratings"].append(data["ratings"][0])
        self.score(data, 2)
        self.score(dict(self.rate(), packet="a" * 64), 2)
        self.score(self.rate(), 2, log=KIT / "template.json")
        key = load(self.key)
        key["mapping"].popitem()
        self.score(self.rate(), 2, key=self.write(key))

    def test_bad_inputs_and_collisions(self):
        self.cli(self.prepare[:-3], 2)
        self.cli([*self.prepare, *self.drafts[:3]], 2)
        for text in [
            "Creator Identity PRIVATE",
            "ChatGPT PRIVATE",
            "PRIVATE.txt",
            "profile: PRIVATE",
            " ",
        ]:
            bad = self.root / "copy"
            bad.write_text(text)
            self.cli([*self.prepare[:-1], bad], 2)
        link = self.root / "link"
        link.symlink_to(CASES)
        self.cli([*self.prepare[:-1], link], 1)
        self.assertFalse(self.packet.exists())
        self.packet.symlink_to(self.root)
        self.cli(self.prepare, 1)
        self.assertFalse(self.review.exists())

    def test_denied_files_and_rollback(self):
        with patch("creator_identity.sources.os.open", side_effect=PermissionError):
            self.cli(self.prepare, 1)
        with patch("creator_identity.evaluation_cli.save_record", side_effect=PermissionError):
            self.cli(self.prepare, 1)
        self.assertEqual(list(self.root.iterdir()), [])
        self.cli(self.prepare)
        self.report.write_text("PRIVATE")
        self.cli(
            [
                "score",
                RUNS,
                "--key",
                self.key,
                "--ratings",
                self.write(self.rate()),
                "--out",
                self.report,
            ],
            1,
        )
        self.assertEqual(self.report.read_text(), "PRIVATE")
