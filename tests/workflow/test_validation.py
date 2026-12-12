"""Exercise the public Bash entry point in isolated, synthetic Git repositories."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASH = shutil.which("bash")
READY = "## B-001 Draft\n\n**State:** Ready\n\n- [ ] Create a draft.\n"
DECISION = "# Decisions\n\n## D-001 Local drafts\n\nKeep drafts on disk.\n"


class ValidationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "test project"
        self.docs = self.root / "docs"
        self.docs.mkdir(parents=True)
        self.checks = self.root / "tools/checks.d"
        self.checks.mkdir(parents=True)
        for tool in ("validate.sh", "validate_workflow.py"):
            shutil.copyfile(ROOT / "tools" / tool, self.root / "tools" / tool)
        # Use a harmless project check so full validation cannot invoke itself.
        (self.checks / "10-first.sh").write_text("echo first-check\n")
        (self.root / "AGENTS.md").write_text("# Test repository\n")
        for name in ("WORKFLOW", "SESSION_LOG", "STATUS"):
            (self.docs / f"{name}.md").write_text(f"# {name}\n")
        self.backlog = self.docs / "BACKLOG.md"
        self.backlog.write_text("# Backlog\n\n" + READY)
        self.decisions = self.docs / "DECISIONS.md"
        self.decisions.write_text(DECISION)

        # Keep the caller's Git directory, identity, hooks and config out of fixtures.
        self.env = {
            "PATH": os.environ["PATH"],
            "TMPDIR": temporary.name,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
        }
        self.git("init", "--quiet", "--template=")
        self.record_baseline()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True)

    def record_baseline(self):
        self.git("add", "docs/DECISIONS.md")
        self.git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "Record synthetic decision",
        )

    def validate(self, expected, *args):
        result = subprocess.run(
            [BASH, str(self.root / "tools/validate.sh"), *args],
            cwd=self.docs,
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
        )
        self.assertEqual(result.returncode, expected, result.stdout)
        return result.stdout

    def test_valid_project_and_help(self):
        report = self.validate(0)
        self.assertIn("[PASS] tools/checks.d/10-first.sh", report)
        self.assertIn("Result: PASSED", report)
        self.assertIn("--read-only", self.validate(0, "--help"))
        for args in (("--base",), ("--base", "--read-only"), ("--unknown",)):
            with self.subTest(args=args):
                self.assertIn("Usage:", self.validate(2, *args))

    def test_required_documents(self):
        workflow = self.docs / "WORKFLOW.md"
        workflow.write_text("  \n")
        self.assertIn("Empty required document", self.validate(1))
        workflow.unlink()
        self.assertIn("Missing required document", self.validate(1))

    def test_duplicate_backlog_ids(self):
        self.backlog.write_text(READY * 2)
        self.assertIn("duplicate B-001", self.validate(1))
        self.backlog.write_text(READY)
        archive = self.docs / "archive/BACKLOG.md"
        archive.parent.mkdir()
        archive.write_text(READY)
        self.assertIn("duplicate B-001", self.validate(1))
        archive.write_text(READY.replace("B-001", "B-002") * 2)
        self.assertIn("duplicate B-002", self.validate(1))

    def test_bad_headings_and_duplicate_decisions(self):
        self.backlog.write_text(READY.replace("B-001", "B-1"))
        self.assertIn("expected a B-XXX", self.validate(1))
        self.backlog.write_text(READY)
        self.decisions.write_text(DECISION + "\n## D-002 Valid\n\n## D-02 Invalid\n")
        self.assertIn("expected a D-XXX", self.validate(1))
        self.decisions.write_text(DECISION + "\n## D-001 Reused\n")
        self.assertIn("duplicate D-001", self.validate(1))

    def test_state_and_criteria(self):
        for state, body in [
            ("Unknown", ""),
            ("Ready", ""),
            ("Ready", "- [ ]  "),
            ("In Progress", "**Owner:**  "),
            ("In Progress", ""),
            ("Done", ""),
            ("Done", "- [x] One\n- [ ] Two"),
            ("Done", "- [x] "),
            ("Idea", "**State:** Ready"),
        ]:
            with self.subTest(state=state, body=body):
                self.backlog.write_text(f"## B-002 Check\n**State:** {state}\n{body}\n")
                self.assertIn("B-002", self.validate(1))

    def test_accepts_all_states_and_ignores_examples(self):
        self.backlog.write_text(
            READY + "\n## B-002 Next\n**State:** Idea\nSee B-001 and D-001.\n"
            "## B-003 Active\n**State:** In Progress\n**Owner:** Creator\n"
            "## B-004 Past\n**State:** Done\n- [x] Checked\n"
            "~~~md\n## B-001 Example\n- [ ] Ignored\n~~~\n"
        )
        self.validate(0)
        self.backlog.write_text("## B-002 Test\n**State:** Ready\n```md\n- [ ] Example\n```\n")
        self.assertIn("B-002", self.validate(1))

    def test_append_only_history(self):
        self.decisions.write_text(DECISION + "\n## D-002 New\n\nA new choice.\n")
        self.validate(0)
        for content in (
            DECISION.replace("disk", "cloud"),
            "# Decisions\n",
            DECISION + "Unreviewed extension\n",
            DECISION.replace("\n", "\r\n"),
        ):
            with self.subTest(content=content):
                self.decisions.write_bytes(content.encode())
                self.assertIn("[FAIL]", self.validate(1))

    def test_explicit_and_missing_baselines(self):
        self.decisions.write_text(DECISION.replace("disk", "cloud"))
        self.record_baseline()
        self.validate(0)
        self.assertIn("edited or deleted", self.validate(1, "--base", "HEAD~1"))
        report = self.validate(2, "--read-only", "--base", "missing-ref")
        self.assertIn("[NOT RUN] Decision baseline", report)
        self.assertIn("INCOMPLETE", report)

    def test_status_limits(self):
        for lines, code, label in [
            (100, 0, "PASS"),
            (101, 0, "WARN"),
            (150, 0, "WARN"),
            (151, 1, "FAIL"),
        ]:
            with self.subTest(lines=lines):
                (self.docs / "STATUS.md").write_text("line\n" * lines)
                self.assertIn(f"[{label}] Status snapshot", self.validate(code))

    def test_read_only_skips_project_code_and_preserves_files(self):
        (self.checks / "20-write.sh").write_text("touch unexpected\nexit 1\n")

        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

        before = snapshot()
        report = self.validate(0, "--read-only")
        self.assertIn("[SKIP] Project scripts", report)
        self.assertNotIn("first-check", report)
        self.assertEqual(before, snapshot())

    def test_long_input_and_no_matching_checkboxes(self):
        self.backlog.write_text("## B-010 Future\n**State:** Idea\n" + "See B-010.\n" * 30000)
        self.validate(0)
        with self.backlog.open("a") as stream:
            stream.write("## B-010 Collision\n**State:** Idea\n")
        self.assertIn("duplicate B-010", self.validate(1))

    def test_order_and_failure_propagation(self):
        (self.checks / "30-last.sh").write_text("echo last-check\n")
        (self.checks / "20-fail.sh").write_text("exit 1\n")
        report = self.validate(1)
        self.assertLess(report.index("first-check"), report.index("[FAIL]"))
        self.assertLess(report.index("[FAIL]"), report.index("last-check"))
        self.assertIn("Result: FAILED", report)

    def test_missing_tool_and_unavailable_project_check(self):
        (self.checks / "20-unavailable.sh").write_text("exit 127\n")
        self.assertIn("[NOT RUN] tools/checks.d/20-unavailable.sh", self.validate(2))
        self.env["PATH"] = str(self.root)
        self.assertIn("Missing required tool: python3", self.validate(2))
        (self.root / "python3").symlink_to(shutil.which("python3"))
        self.assertIn("Missing required tool: git", self.validate(2))

    def test_incomplete_takes_precedence_over_failures(self):
        (self.checks / "20-fail.sh").write_text("exit 1\n")
        report = self.validate(2, "--base", "missing-ref")
        self.assertIn("[FAIL] tools/checks.d/20-fail.sh", report)
        self.assertIn("Result: INCOMPLETE", report)

    def test_no_project_checks(self):
        (self.checks / "10-first.sh").unlink()
        self.assertIn("No project checks", self.validate(2))


if __name__ == "__main__":
    unittest.main()
