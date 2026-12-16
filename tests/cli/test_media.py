"""Exercise offline boundaries without requiring optional media software."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from creator_identity import media
from creator_identity.evidence import Extraction, Observation, describe, topics_for
from creator_identity.sources import read_source

HEADER = "level page_num block_num par_num line_num word_num left top width height conf text"
PAGE = "1 1 0 0 0 0 0 0 100 50 -1 ".replace(" ", "\t")
WORD = "5 1 1 1 1 1 10 20 25 15 94 ".replace(" ", "\t")


def tsv(*rows):
    return "\n".join([HEADER, PAGE, *rows]).encode()


def segments(*pairs):
    return json.dumps(
        {
            "transcription": [
                {"offsets": {"from": a, "to": b}, "text": "Basil"} for a, b in pairs
            ]
        }
    ).encode()


class OutputTests(unittest.TestCase):
    def test_words_are_inert_and_grouped_by_line(self):
        second = "5 1 1 1 1 2 40 10 50 20 82 ".replace(" ", "\t")
        raw = tsv(
            WORD + "Café",
            second + "$(touch FILE)",
            WORD.replace("\t1\t1\t10", "\t2\t1\t10") + "<b>Hi</b>",
        )
        first, last = media.parse_ocr(raw, 2, 3100)
        self.assertEqual(first.text, "Café $(touch FILE)")
        self.assertEqual(last.text, "<b>Hi</b>")
        loc = first.locator
        self.assertEqual((loc.left, loc.top, loc.width, loc.height), (10, 10, 80, 25))
        self.assertEqual(loc.confidence, 88)
        self.assertIn("3100 ms", describe(Observation(id=1, **first.model_dump())))
        self.assertIsNone(media.parse_ocr(raw, 2, None)[0].locator.frame_ms)
        self.assertEqual(media.parse_ocr(tsv(), 2, None), [])

    def test_invalid_ocr_is_rejected(self):
        for raw in [
            b"secret",
            tsv("bad row"),
            tsv(WORD + "\x1b[2J"),
            tsv(PAGE),
            *(tsv(WORD.replace("94", s) + "bad") for s in ("nan", "-1", "101")),
            tsv(WORD.replace("25", "200") + "outside"),
        ]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                media.parse_ocr(raw, 1, None)

    def test_speech_offsets_and_invalid_intervals(self):
        speech = media.transcription(segments((0, 900)), 1, 450, 1000)[0]
        self.assertEqual((speech.locator.start_ms, speech.locator.end_ms), (450, 1350))
        for raw in [
            b"{}",
            b"not JSON",
            segments((0, False)),
            segments((0.1, 1)),
            segments((0, 1001)),
            segments((999, 999)),
            segments((-1, 1)),
            segments((10, 30), (5, 25)),
        ]:
            with self.subTest(raw=raw), self.assertRaises((ValueError, KeyError)):
                media.transcription(raw, 1, 0, 1000)
        with self.assertRaises(ValueError):
            media.transcription(segments((0, 90)), 1, -100, 1000)

    def test_sample_limits_and_gaps(self):
        for times in ([], [5], [0, 999], [0, 1500, 1000], list(range(0, 61000, 1000))):
            with self.assertRaises(ValueError):
                Extraction(
                    slot=1,
                    operation="frames",
                    status="ok",
                    detail="sampled",
                    frame_times_ms=times,
                )
        with self.assertRaises(ValueError):
            Extraction(slot=1, operation="ocr", status="ok", detail="text", frame_times_ms=[0])


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "private.mp4"
        self.path.write_bytes(b"\0\0\0\x10ftypisom" + bytes(4))
        self.source = read_source(self.path)

    def test_speech_and_multiple_frames_are_one_source(self):
        items = media.transcription(segments((0, 900)), 1, 0, 1000)
        for t in [0, 3000]:
            items.extend(media.parse_ocr(tsv(WORD + "BASIL"), 1, t))
        observations = [
            Observation(id=i, **item.model_dump()) for i, item in enumerate(items, 1)
        ]
        (topic,) = topics_for(observations, {1: self.source})
        self.assertEqual(
            (topic.mentions, topic.distinct_sources, topic.recurring), (3, 1, False)
        )

    def test_no_decoding_links_or_substitutions(self):
        link = self.root / "alias"
        link.symlink_to(self.path)
        moved = self.root / "other"
        with patch("creator_identity.media.run_tool") as child:
            for replacement in (b"short", bytes(16)):
                moved.write_bytes(replacement)
                for path in (moved, link, self.root):
                    found, ops = media.extract(1, self.source, path, None)
                    self.assertFalse(found)
                    self.assertEqual(ops[0].status, "failed")
            child.assert_not_called()
        moved.write_bytes(self.path.read_bytes())
        media.verified_copy(
            moved, self.root / "copy", self.source.sha256, self.source.byte_count
        )
        self.assertEqual((self.root / "copy").read_bytes(), self.path.read_bytes())

    def test_missing_tools_and_model_are_visible(self):
        with patch.dict(os.environ, {"PATH": ""}, clear=True):
            preview = media.preflight(self.source, self.path, None)
            for capability in (*media.TOOLS, "--model"):
                self.assertIn(capability, preview)
            found, ops = media.extract(1, self.source, self.path, None)
            self.assertFalse(found)
            self.assertEqual(ops[0].detail, "ffprobe unavailable")
            self.assertIn(
                "unavailable", media.preflight(self.source, self.root / "missing", None)
            )

    def test_interrupt_and_invalid_probe_cleanup(self):
        folders = []

        def fail(folder, name, args):
            folders.append(folder)
            self.assertEqual(name, "ffprobe")
            self.assertEqual((folder / "input").read_bytes(), self.path.read_bytes())
            self.assertEqual(folder.stat().st_mode & 0o077, 0)
            self.assertFalse(any(str(self.path) in arg for arg in args))
            for key, value in [
                ("-protocol_whitelist", "file"),
                ("-enable_drefs", "0"),
                ("-use_absolute_path", "0"),
                ("-f", "mov"),
            ]:
                self.assertEqual(args[args.index(key) + 1], value)
            if len(folders) == 1:
                raise KeyboardInterrupt
            return b"private garbage", b"private diagnostics"

        with patch("creator_identity.media.run_tool", side_effect=fail):
            with self.assertRaises(KeyboardInterrupt):
                media.extract(1, self.source, self.path, None)
            _, ops = media.extract(1, self.source, self.path, None)
        self.assertEqual(ops[0].status, "failed")
        self.assertNotIn("private", ops[0].detail)
        self.assertFalse(any(p.exists() for p in folders))

    def test_real_child_timeout_limits_environment_and_redaction(self):
        with (
            patch("creator_identity.media.shutil.which", return_value=sys.executable),
            patch.dict(os.environ, {"PRIVATE_TEST": "value"}),
        ):

            def run(code, timeout=5):
                return media.run_tool(self.root, "ffprobe", ["-IB", "-c", code], timeout)

            out, _ = run("import os; print('PRIVATE_TEST' in os.environ)")
            self.assertEqual(out, b"False\n")
            with self.assertRaisesRegex(media.Unavailable, "^ffprobe timed out$"):
                run("import time; time.sleep(10)", 0.1)
            with self.assertRaisesRegex(media.Unavailable, "^ffprobe failed$"):
                run("import sys; sys.exit('private details')")
            with patch.object(media, "OUTPUT_LIMIT", 32):
                for stream in ("stdout", "stderr"):
                    with self.assertRaisesRegex(media.Unavailable, "^ffprobe output limit$"):
                        run(f"import sys; sys.{stream}.write('x'*200)")

    def test_missing_or_duplicate_presentation_times_fail(self):
        (self.root / "frame001.png").touch()
        line = b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 0 pts_time:0\n"
        for log in [b"", line * 2, line.replace(b"time:0", b"time:nan")]:
            with (
                patch.object(media, "run_tool", return_value=(b"", log)),
                self.assertRaises(ValueError),
            ):
                media.frames(self.root, [], True)
