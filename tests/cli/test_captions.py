"""Exact timing and whole-file rejection for synthetic caption inputs."""

import unittest

from creator_identity.captions import UnsupportedCaptions, decode_text, parse_captions


class CaptionTests(unittest.TestCase):
    def test_untimed_unicode(self):
        self.assertEqual(decode_text("\ufeff  Café\r\n薄荷\r\n".encode()), "  Café\n薄荷\n")
        for data in (b"\xff", b"\x00text", b" \n ", b"\xef\xbb\xbf", b"\x1b[2J"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                decode_text(data)

    def test_srt_bom_crlf_and_gap(self):
        track = "\ufeff1\r\n00:00:01,250 --> 00:00:03,875\r\nCafé\r\n薄荷\r\n\r\n2\r\n01:02:03,004 --> 01:02:04,005\r\nEnd"
        first, second = parse_captions(decode_text(track.encode()), "srt")
        self.assertEqual((first.start_ms, first.end_ms, first.text), (1250, 3875, "Café\n薄荷"))
        self.assertEqual((second.start_ms, second.end_ms), (3723004, 3724005))

    def test_vtt_identifier_notes_settings_equal_and_overlapping_starts(self):
        track = (
            "WEBVTT Sample\n\nNOTE comment\nSkip me\n\n"
            "seedling\n00:01.250 --> 00:03.875 align:start position:20%\nA\nB\n\n"
            "00:00:01.250 --> 00:02.001\nC\n\n00:02.000 --> 00:02.100\nD\n"
        )
        cues = parse_captions(track, "vtt")
        self.assertEqual(
            [(c.start_ms, c.end_ms, c.text) for c in cues],
            [(1250, 3875, "A\nB"), (1250, 2001, "C"), (2000, 2100, "D")],
        )

    def test_malformed_document_never_yields_a_partial_track(self):
        valid = "WEBVTT\n\n00:01.000 --> 00:02.000\nA\n\n"
        for bad in [
            "00:00.001 --> 00:05.000\nB",
            "00:04.000 --> 00:04.000\nB",
            "00:04.000 --> 00:03.999\nB",
            "00:60.001 --> 01:01.000\nB",
            "00:03,001 --> 00:04.000\nB",
            "00:03.01 --> 00:04.000\nB",
            "00:03.000 --> 00:04.000\n ",
            "00:03.000 --> 00:04.000\nB\n00:05.000 --> 00:06.000\nC",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_captions(valid + bad, "vtt")
        for track, kind in [
            ("WEBVTT\n\nNOTE only\n", "vtt"),
            ("00:00.000 --> 00:01.000\nB", "vtt"),
            ("00:00:00,000 --> 00:00:01,000\nB", "srt"),
            ("1\n00:00:00.000 --> 00:00:01.000\nB", "srt"),
        ]:
            with self.subTest(track=track), self.assertRaises(ValueError):
                parse_captions(track, kind)
        with self.assertRaises(UnsupportedCaptions):
            parse_captions("WEBVTT\n\nSTYLE\n::cue { color: blue }\n\n", "vtt")
