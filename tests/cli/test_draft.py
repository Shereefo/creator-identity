"""Check the extraction rules and the shared contract behind both formats."""

import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from creator_identity.draft import make_draft
from creator_identity.models import CreatorProfile, Draft, Transcript
from creator_identity.render import elapsed, render_json, render_markdown

EXAMPLE = Path(__file__).resolve().parents[2] / "examples/basil.json"


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXAMPLE.read_bytes())

    def draft(self):
        return make_draft(Transcript.model_validate(self.data))

    def test_sentence_fallback_and_whitespace(self):
        self.data["segments"] = [{"start_seconds": 0, "text": "  Winter\n  basil.  "}]
        draft = self.draft()
        self.assertEqual(draft.title, "Winter basil")
        self.assertEqual(draft.description, "Winter basil.")
        self.assertEqual(draft.chapters[0].label, draft.title)

    def test_keep_question_and_remainder(self):
        self.data["segments"][0]["text"] = "Dry soil?\t Water now!  Then wait."
        draft = self.draft()
        self.assertEqual(draft.title, "Dry soil?")
        self.assertEqual(draft.description, "Water now! Then wait.")

    def test_unicode_and_markup_are_data(self):
        self.data["segments"][0]["text"] = (
            "Café & thé.\n![preview](image.png) <script> *plant* 🌿"
        )
        draft = self.draft()
        self.assertIn("🌿", render_json(draft))
        self.assertEqual(Draft.model_validate_json(render_json(draft)), draft)
        markdown = render_markdown(draft)
        self.assertIn("Café &amp; thé", markdown)
        self.assertIn(r"\!\[preview\]\(image.png\) &lt;script&gt; \*plant\* 🌿", markdown)
        self.assertNotIn("<script>", markdown)

    def test_input_changes_flow_into_both_outputs(self):
        self.data["segments"][-1] = {"start_seconds": 3601, "text": "Make pesto! Blend."}
        draft = self.draft()
        self.assertEqual(
            json.loads(render_json(draft))["chapters"][-1],
            {"start_seconds": 3601, "label": "Make pesto!"},
        )
        self.assertIn("- 01:00:01 Make pesto!", render_markdown(draft))

    def test_timestamp_is_copied_verbatim(self):
        original = self.draft()
        timestamp = "2025-08-10T12:34:56.789+00:00"
        self.data["generated_at"] = timestamp
        changed = self.draft()
        for render in (render_json, render_markdown):
            self.assertEqual(
                render(changed), render(original).replace(original.generated_at, timestamp)
            )

    def test_hour_boundary(self):
        self.assertEqual(elapsed(3599), "59:59")
        self.assertEqual(elapsed(3600), "01:00:00")

    def test_output_model_rejects_invalid_fields_and_order(self):
        valid = self.draft().model_dump()
        for changes in [
            {"title": " "},
            {"description": None},
            {"chapters": []},
            {"chapters": list(reversed(valid["chapters"]))},
            {"chapters": [{"label": "", "start_seconds": 0}]},
            {"extra": True},
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                Draft.model_validate(valid | changes)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.transcript = Transcript.model_validate_json(EXAMPLE.read_bytes())
        self.fields = {
            "audience": "readers",
            "tone": "friendly",
            "preferred_words": {},
            "title_style": "plain",
        }

    def test_each_preference_changes_only_the_expected_copy(self):
        base = make_draft(self.transcript, CreatorProfile(**self.fields))
        copy = "Learn when to water and how to harvest."
        self.assertEqual(base.title, "Grow basil indoors")
        self.assertEqual(base.description, f"Welcome, readers! {copy}")
        cases = [
            ("audience", " new\n cooks ", {"description": f"Welcome, new cooks! {copy}"}),
            ("tone", "direct", {"description": f"For readers — {copy}"}),
            ("preferred_words", {"basil": "mint"}, {"title": "Grow mint indoors"}),
            ("title_style", "uppercase", {"title": "GROW BASIL INDOORS"}),
        ]
        for name, value, expected in cases:
            with self.subTest(field=name):
                profile = CreatorProfile(**(self.fields | {name: value}))
                result = make_draft(self.transcript, profile)
                self.assertEqual(result.model_dump(), base.model_dump() | expected)

    def test_reuse_and_single_pass_before_styling(self):
        profile = CreatorProfile(
            audience="basil readers",
            tone="friendly",
            preferred_words={"basil": "thé", "thé": "tea", "Welcome": "Hello"},
            title_style="uppercase",
        )
        self.assertEqual(make_draft(self.transcript, profile).title, "GROW THÉ INDOORS")
        text = "Basil, basil, basilicas, basil_2 and thé."
        other = Transcript.model_validate(
            {
                "generated_at": self.transcript.generated_at,
                "segments": [{"start_seconds": 0, "text": text}],
            }
        )
        result = make_draft(other, profile)
        self.assertEqual(result.title, "BASIL, THÉ, BASILICAS, BASIL_2 AND TEA")
        self.assertEqual(
            result.description,
            "Welcome, basil readers! Basil, thé, basilicas, basil_2 and tea.",
        )
        self.assertEqual(result.chapters[0].label, text[:-1])

    def test_audience_markup_is_literal(self):
        audience = "<b> *cooks* [link](file)"
        profile = CreatorProfile(**(self.fields | {"audience": audience}))
        result = make_draft(self.transcript, profile)
        self.assertIn(audience, json.loads(render_json(result))["description"])
        self.assertIn(r"&lt;b&gt; \*cooks\* \[link\]\(file\)", render_markdown(result))

    def test_partial_preferences_are_independent(self):
        from creator_identity.models import PartialProfile

        base = make_draft(self.transcript).model_dump()
        for fields, changes in [
            ({"stage": "unsure", "niches": []}, {}),
            ({"discovery_answers": {"emerging": "PRIVATE_SAMPLE"}, "niches": ["herbs"]}, {}),
            ({"tone": "direct"}, {}),
            ({"audience": "readers"}, {}),
            ({"preferred_words": {"indoors": "inside"}}, {"title": "Grow basil inside"}),
            ({"title_style": "uppercase"}, {"title": "GROW BASIL INDOORS"}),
            (
                {"tone": "friendly", "audience": "readers"},
                {"description": "Welcome, readers! " + base["description"]},
            ),
        ]:
            with self.subTest(fields=fields):
                profile = PartialProfile(schema_version=2, **fields)
                self.assertEqual(
                    make_draft(self.transcript, profile).model_dump(), base | changes
                )
