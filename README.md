# Creator Identity

Turn a timestamped transcript into an editable YouTube title, description
and chapter list. This deterministic Python demo writes JSON for tools and
Markdown for review. You can also [organize local project sources](#import-project-sources)
and [review evidence](#analyze-and-review-evidence) before drafting.
[Explore possible directions](#explore-possible-directions) even if you have never published.
You can also [edit chapters separately](#create-and-edit-chapters) and export a timestamp list.
[Prepare a video brief](#prepare-a-video-brief) and check chapter timing after a trim.
Drafting and [request previews](#preview-a-summary-request) work offline.
Only the optional OpenAI summary command can send selected text.

## Setup

From the repository root on macOS or Linux with Python 3.12, run

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
```

Setup may download packages. The lock pins Pydantic, Ruff and their transitive
dependencies with wheel hashes. Run the bundled module from this checkout.
No activation, API key or account is needed for local work.

## Try the basil example

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --out-dir drafts/basil
```

Open `drafts/basil/draft.md` to review the result. The complete file looks like this.

```markdown
# Grow basil indoors

Learn when to water and how to harvest.

## Chapters

- 00:00 Grow basil indoors
- 00:45 Check the soil before watering
- 01:30 Harvest above a pair of leaves

Generated at 2026-01-15T12:00:00Z
```

The companion `drafts/basil/draft.json` carries the same `title`, `description`
and `generated_at` values. Each entry in `chapters` has a `label` and the original
integer `start_seconds`. For example, the final chapter starts at 90 seconds.

**Choose a new output directory for every run.** To keep the first draft while
trying a change, use `--out-dir drafts/basil-v2`. The command validates and
renders both exports, then writes them and a local `profile-reference.json`
to a temporary sibling directory. It renames that directory into place
once all three writes succeed. It refuses existing
destinations, including symlinks, and cleans up temporary files on handled errors.
The repository ignores `drafts/`. Keep personal data out of the checkout.

## Personalize a draft

The transcript supplies the video content. A reusable creator profile sets
the audience and writing preferences for the title and description.
**With a tone selected, the audience appears in both files.** Choose words you would share
with viewers. Keep real profiles outside the checkout.

Try the synthetic [friendly](examples/profiles/friendly.json) and
[direct](examples/profiles/direct.json) profiles on the same transcript.

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --profile examples/profiles/friendly.json --out-dir drafts/friendly
.venv/bin/python -m creator_identity draft examples/basil.json --profile examples/profiles/direct.json --out-dir drafts/direct
```

| Profile | Title | Description |
| --- | --- | --- |
| Omitted | Grow basil indoors | Learn when to water and how to harvest. |
| Friendly | Grow basil inside | Welcome, new gardeners! Learn when to water and how to harvest. |
| Direct | GROW BASIL INDOORS | For home cooks — Learn when to water and how to pick. |

The first chapter stays `00:00 Grow basil indoors` in all three drafts.
Profiles leave every chapter and timestamp intact. Omit `--profile` to use
the original extraction rules. The CLI only reads a profile you specify.

### Create a profile with guided questions

Choose a new filename in an existing folder outside the checkout. The
profile contains readable preferences. The command displays them for review
and saves only when you answer `yes`. Try it first in a temporary folder.

```bash
workspace=$(mktemp -d)
.venv/bin/python -m creator_identity profile create --out "$workspace/garden.json"
```

Choose a starting point or press Enter to skip. Each stage offers one
optional question. All stages have the same access to drafting.

| Enter | Explore |
| --- | --- |
| `aspiring` | Interests and things you enjoy explaining |
| `emerging` | Work you have enjoyed creating, including unpublished projects |
| `established` | What you want to keep or change about your voice |
| `unsure` | What you would like help figuring out |

For a quick start, enter `aspiring`, then `Growing herbs`. Press Enter to
finish and type `yes` to save. You can also skip both discovery and all
preferences. No audience, niche or published work is required.

Before finishing you can choose `identity` to record optional lists,
`preferences` to customize drafts, or `stage` to revisit your starting
point. For the friendly example, choose `preferences`, enter `new gardeners`,
then `friendly`. Replace `indoors` with `inside`. Press Enter at the next
word prompt, choose `plain`, press Enter to finish and type `yes` to save.

To collect ideas and writing samples, select `discovery` when you're ready
to finish the profile. Confirm the profile first. Then enter a separate
collection path or press Enter to skip. The suggested starting question
depends on your stage. All categories are available to everyone. Cancelling
the collection leaves your saved profile intact.

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --profile "$workspace/garden.json" --out-dir "$workspace/basil"
```

The quick start produces **Grow basil indoors**. The friendly preferences
produce **Grow basil inside**. Reuse the
same profile path with another transcript and a fresh output directory.
For long-term use, choose a permanent folder when creating the profile.

To explore a different stage later, save a new copy.

```bash
.venv/bin/python -m creator_identity profile change-stage "$workspace/garden.json" --out "$workspace/next.json"
.venv/bin/python -m creator_identity draft examples/basil.json --profile "$workspace/next.json" --out-dir "$workspace/next"
```

Try `emerging`, enter `Growing mint`, then confirm with `yes`. Your original
file stays intact. The copy retains earlier answers by stage. Returning to
a stage lets you keep its answer or explicitly replace it. Changing stage
alone leaves draft content unchanged.

Invalid answers prompt a retry. At confirmation, Enter or `no` cancels.
Saving and declining both return 0 with a message. Ctrl-C returns 130.
Incomplete input or a missing option returns 2. File errors return 1.
Saving requires a folder that supports hard links. Existing files and
symlinks are protected.

### Review and edit a profile

Try this with the temporary garden profile above. Review and edit display
saved values in the terminal. Use a private session.

```bash
.venv/bin/python -m creator_identity profile review "$workspace/garden.json"
.venv/bin/python -m creator_identity profile edit "$workspace/garden.json" --out "$workspace/edited.json"
```

Choose `title_style`, then `replace`, then `uppercase`. Press Enter at the
field prompt, review the new copy and type `yes`. The original stays intact.
Editing a legacy profile produces a version 2 copy.

- Select a field and choose `clear` to omit it. Enter keeps the current value.
  Replacing a list or word mapping asks for the complete new set.
- Choose `answer` to change or clear an answer for just one stage.
  Clearing `stage` retains the answers. An omitted stage differs from `unsure`.

### Check which profile a draft used

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --profile "$workspace/edited.json" --out-dir "$workspace/updated"
.venv/bin/python -m creator_identity profile used "$workspace/updated"
.venv/bin/python -m creator_identity profile used "$workspace/updated" --check "$workspace/edited.json"
```

Look for an uppercase title in the draft and a match in the terminal.
The local reference records the original filename and a SHA-256 fingerprint
of the file bytes. Even whitespace changes the fingerprint. The filename
must be printable and contain no backslash. The CLI opens only a comparison
file you explicitly supply. The match checks bytes against the saved record
and cannot verify who created either file.

**Share only the reviewed `draft.md` and `draft.json` exports.** A filename
can identify you and a fingerprint can link drafts. The reference omits
folders and profile contents. It remains after you delete the profile.
New unprofiled drafts record that choice. Older drafts without a reference
report an unknown profile.

To remove just the temporary edited profile, run the following command,
check the path and type `delete`. Any other answer cancels.

```bash
.venv/bin/python -m creator_identity profile delete "$workspace/edited.json"
```

### Profile file format

New files use `"schema_version": 2`. Even `{"schema_version": 2}` works.
Omit unknown fields instead of using null. The optional `stage` and
`discovery_answers` use the stage names above. Each answer maps a stage
name to text. The optional lists `niches`, `personality_traits`,
`brand_values`, `writing_preferences` and `phrases_to_avoid` accept
nonblank entries unique within each list ignoring case and repeated spaces.
These details stay in your profile. The CLI does not yet suggest niches
or check phrases to avoid.

Only the four preferences below affect drafts. In version 2, each is
optional. A greeting requires both audience and tone. Existing unversioned
UTF-8 JSON profiles still require exactly these four fields.

```json
{
  "audience": "new gardeners",
  "tone": "friendly",
  "preferred_words": {"indoors": "inside"},
  "title_style": "plain"
}
```

- `audience` is nonblank text. Repeated whitespace becomes one space.
- `preferred_words` maps single words to single words using Unicode letters
  only. Use `{}` to keep the original wording. Matching is case-sensitive.
  For example, `water` matches `water,` but skips `Water` and `watering`.
  The CLI replaces each original word once in the title and description.
- `title_style` preserves the resulting title with `plain` or capitalizes
  every letter with `uppercase`.
- `tone` adds an English introduction after word replacement.
  Choose `friendly` for “Welcome, new gardeners!” or `direct` for
  “For new gardeners —” with the example audience.

These rules apply your choices literally. Review word swaps for changes in
meaning and check that the introduction fits the rest of the description.

## Collect ideas and writing samples

Use discovery even if you have no profile or published videos. Collections
are readable local JSON files. Keep them outside the checkout. Review prints
the full text in your terminal. Drafting never loads a collection. A sample
about an old giveaway cannot add that promise to a new draft.

Start with a synthetic interest in a temporary folder.

```bash
workspace=$(mktemp -d)
.venv/bin/python -m creator_identity discovery create --out "$workspace/ideas.json"
```

1. Enter `interest`, then press Enter to type a single line.
2. Enter `Indoor gardening` and label the source `Personal notes`.
3. Choose `discovery` to mark the entry for identity exploration.
4. At the next category prompt, press Enter to finish and type `yes` to save.

Add a writing sample. Choose a new destination to keep the original intact.

```bash
.venv/bin/python -m creator_identity discovery add "$workspace/ideas.json" --out "$workspace/more.json"
```

Choose `description`, then `paste`. Paste the following three lines.
The final period on a line by itself ends the sample.

```text
Grow basil on a windowsill.
Start with a sunny spot.
.
```

Enter `Previous video` as the source label, then `style` for writing style.
Press Enter at the category prompt and confirm with `yes`.

```bash
.venv/bin/python -m creator_identity discovery review "$workspace/more.json"
```

Look for one interest under Identity Discovery and one description under
Writing Style. Review groups entries by purpose and category. It displays
your material without recommending a niche or changing your preferences.

You can choose `interest`, `skill`, `aspiration`, `idea`, `caption`, `title`
or `description` for either purpose. Choose `file` to import one local UTF-8
text file as one entry. The collection stores the text and your source
label. It omits the file path. Use a nonblank label and content. Repeated
text within the same category and purpose counts as a duplicate even if
case, spacing or the label differs.

Each confirmed save creates a new file. Retain or remove each copy yourself.
Declining or finishing with no additions writes nothing. Invalid collections,
invalid UTF-8 and incomplete input return 2. File errors return 1 and
Ctrl-C returns 130.

### Remove retained material

The following command shows the full inventory. Use a private terminal.

```bash
.venv/bin/python -m creator_identity discovery remove "$workspace/more.json" --out "$workspace/filtered.json"
```

Select `2` to leave out the description from the example, then confirm with
`yes`. For several entries, separate their numbers with spaces. Enter cancels.
The retained entries keep their original order, source labels and purposes.
A collection must contain at least one entry.

**Earlier copies still contain the original material.** To remove all entries
from a file, or discard the original after checking a filtered copy, select
that file separately. For the temporary example, run

```bash
.venv/bin/python -m creator_identity discovery delete "$workspace/more.json"
```

Both delete commands permanently remove one validated file after you check
the displayed path and type `delete`. They reject symlink targets and recheck
the file after confirmation. Use a private folder with no concurrent writers.
Other copies, imported sources and draft folders stay intact.

## Import project sources

Start with what you have. Use a private terminal and a folder outside the
checkout. No creator profile or channel is required. A source list lets
you review notes, captions and references to media together. The separate
`draft` command still takes timestamped transcript JSON.

Try these synthetic notes and captions. The notes mention basil and the
captions mention mint. Both observations should remain available for review.

```bash
workspace=$(mktemp -d)
printf 'Grow basil indoors.\nUse a sunny window.\n' > "$workspace/notes.txt"
printf 'WEBVTT\n\n00:01.250 --> 00:03.875\nMint needs water.\n' > "$workspace/captions.vtt"
.venv/bin/python -m creator_identity sources import "$workspace/notes.txt" "$workspace/captions.vtt" --out "$workspace/garden.json"
```

1. Check the preview. Look for untimed notes and a cue from 1250 to 3875 ms.
2. Choose `both` for the notes. Press Enter for the captions to keep them
   in this project only.
3. Enter `Windowsill herbs` as the working title and press Enter for its
   use. Press Enter again to skip tags. Each optional field has its own
   choice. Tags are a single comma-separated text field.
4. Review the two use columns and type `yes` to save. Enter or `no` cancels.

| Choice | Use in this project | Allow identity discovery |
| --- | --- | --- |
| `project` or Enter | Yes | No |
| `discovery` | No | Yes |
| `both` | Yes | Yes |
| `exclude` | Omit from the list | No |

At least one source must have project use. Discovery choices stay in this
list. They never change a profile, add to a discovery collection or
generate recommendations.

```bash
.venv/bin/python -m creator_identity sources review "$workspace/garden.json"
.venv/bin/python -m creator_identity sources review "$workspace/garden.json" --check "$workspace/captions.vtt"
```

Review shows the saved text and every cue even if the originals moved.
The second command compares one file by SHA-256. Expect a match for
source 2. A match checks the supplied bytes against the saved fingerprint.
It cannot authenticate a list someone has edited.

### Include local media

To try mixed input, place a synthetic clip named `video.mp4` and a test
image named `plant.jpg` in the same temporary folder. Run

```bash
.venv/bin/python -m creator_identity sources import "$workspace/notes.txt" "$workspace/video.mp4" "$workspace/plant.jpg" --out "$workspace/mixed.json"
```

Press Enter for each source and both optional fields, then type `yes`.
The media should appear as referenced and unanalyzed. Import checks basic
file signatures and reads the bytes to compute fingerprints. It does
not decode, transcribe, copy or upload media or extract GPS data.

| Inputs | Supported subset |
| --- | --- |
| TXT | Nonblank UTF-8 text, treated as untimed. |
| SRT | Numbered cues with comma milliseconds. |
| VTT | WEBVTT header, optional identifiers, dot milliseconds and optional hours. NOTE blocks and cue settings are omitted. STYLE and REGION blocks are unsupported. |
| MP4, MOV | Leading `ftyp` box with a recognized MP4 brand or QuickTime brand for MOV. This check cannot establish playability. |
| JPG, JPEG, PNG | JPEG or PNG signature, including screenshots in either format. |

Text and captions accept a UTF-8 BOM and LF or CRLF. Cue starts may overlap
or coincide. A decreasing start, empty cue or nonpositive duration rejects
that file. The CLI numbers rejected inputs and lets you confirm the remaining
selection. It skips duplicates by content and rejects directories, symlinks
and unsupported inputs. Choose a new destination for each save.

**Keep the list private.** It stores readable text and metadata, cue times,
filenames, sizes, fingerprints and use selections. Review prints saved text
to the terminal. Sharing the JSON can disclose that information. Code 0
means saved, reviewed or cancelled. Code 1 indicates a file error, 2 means
invalid data or incomplete input, and Ctrl-C returns 130.

## Analyze and review evidence

Use the [notes and captions example](#import-project-sources) above.
The Python setup is enough for text. Run each command and type `yes` at
the analysis preview to save a new file.

```bash
.venv/bin/python -m creator_identity analyze "$workspace/garden.json" --out "$workspace/evidence.json"
.venv/bin/python -m creator_identity evidence review "$workspace/evidence.json"
.venv/bin/python -m creator_identity analyze "$workspace/garden.json" --purpose discovery --out "$workspace/discovery-evidence.json"
```

Project review shows the notes by line, the caption with both times and the
working title as creator context. Discovery includes only the notes you
marked `both`. Each run honors the saved use for each file and field.
Repeat `--exclude 2`, `--exclude title` or `--exclude tags` as needed to
narrow the selection. Source numbers stay the same as in `sources review`.

**What counts as evidence?** A mention links to its observation IDs. A topic
recurs when it appears in at least two files with different SHA-256 digests.
Repeated words, speech and frames can add mentions from the same file.
Context adds no independent source. Tags stay together as comma-separated
phrases. Other text uses case-folded Unicode words and drops these English
words from topic counts — `a an and are for in is it of on or the this to with`.

Two plant names alone don't establish a disagreement. To compare the first
note with the caption, save a reviewed copy.

```bash
.venv/bin/python -m creator_identity evidence review "$workspace/evidence.json" --out "$workspace/reviewed.json"
```

1. Enter `1 3` to group those observation IDs. Press Enter on the next
   empty line to finish adding groups. Explicit claims like “Herb: mint”
   and “The herb is basil” can also form a group automatically.
2. Choose a listed ID, enter `correct` and supply your wording, or enter
   `unresolved`. Enter keeps the previous decision or leaves a new one open.
3. Inspect the summary and type `yes`. The new file keeps all observations.
   Review it again without `--out` to read it without any originals.

Keep reports outside the checkout. They contain readable private text,
filenames, fingerprints and decisions. Review prints them to your terminal.
Treat recognized text as untrusted. Neither frequency nor a machine reading
establishes a fact. No profile, stage, collection or draft changes.

### Try real media offline

Media support is optional. Follow the [tested setup and synthetic fixture
recipe](docs/B-012-media-walkthrough.md) first. From the same shell, use
the recipe's `offline_cli` function to block networking for the entire run.

```bash
offline_cli sources import "$work/garden.mp4" "$work/notes.txt" "$work/packet.jpg" "$work/screen.png" --out "$work/list.json"
offline_cli analyze "$work/list.json" --media 1 "$work/garden.mp4" --media 3 "$work/packet.jpg" --media 4 "$work/screen.png" --model "$model" --out "$work/report.json"
offline_cli evidence review "$work/report.json"
offline_cli evidence review "$work/report.json" --out "$work/checked.json"
offline_cli evidence review "$work/checked.json"
```

- Press Enter for all four sources and both optional fields, then type
  `yes`. For analysis, check the listed operations and type `yes` again.
  Resupply the exact media bytes by saved source number. Renaming is fine.
  A saved name is never used to open a file.
- Look for estimated speech mentioning basil, title cards at 0 and 3000 ms,
  a note naming mint and OCR boxes for BASIL and GARDEN NOTES. Inspect the
  disagreement. Skip manual grouping with Enter, type `correct`, enter
  `both herbs`, then confirm with `yes`. Check that both originals remain
  visible alongside your correction.
- To try a missing input, omit `--media 3 "$work/packet.jpg"` and choose a
  new output path. Skipped, failed or truncated operations require another
  explicit `yes` to save. With no usable observations, nothing is saved.
  Tool or I/O failures that prevent a save return 1. Invalid input or EOF
  returns 2, interruption returns 130 and success or cancellation returns 0.

## Explore possible directions

Start with the [synthetic interest and writing sample](#collect-ideas-and-writing-samples)
above. You can also use a collection with just one unpublished idea.
No profile, stage, channel, network or media software is required.

```bash
.venv/bin/python -m creator_identity recommendations create --collection "$workspace/more.json" --out "$workspace/options.json"
.venv/bin/python -m creator_identity recommendations review "$workspace/options.json"
.venv/bin/python -m creator_identity recommendations review "$workspace/options.json" --out "$workspace/decisions.json"
.venv/bin/python -m creator_identity recommendations reassess "$workspace/decisions.json" --out "$workspace/revised.json"
```

1. Check the private preview. Nothing starts selected. Enter `E1 E2` to
   include both entries, then `yes` to analyze. Expect “Indoor gardening”
   as a tentative niche and a brief opening as a voice option. The basil
   description was marked for style, so it contributes no topic or audience.
   Type `yes` again to save.
2. Review without `--out` to inspect the evidence and choices. You can move
   the originals and still read this report.
3. In the editable review, type `refine`, then `Windowsill herbs` for the
   niche. Type `accept` for the opening and confirm the summary with `yes`.
   You can also `reject` or `defer` each option. Enter keeps the current choice.
4. During reassessment enter `E2` to exclude the sample. Inspect the changes
   and type `yes`. The refined niche remains. The previous voice choice
   appears in history for review, with its supporting sample removed.

Use `all` to include or exclude every displayed source. Enter at the source
prompt cancels. Each save needs a new destination. **Decisions stay in
the report.** Use [manual profile editing](#review-and-edit-a-profile)
separately if you want a change. No recommendation updates your stage,
writes preferences or changes a draft.

### Combine discovery inputs

Add up to one of each input type to `recommendations create`. For example,
after the [notes and captions walkthrough](#analyze-and-review-evidence),
try the following with its discovery report.

```bash
.venv/bin/python -m creator_identity recommendations create --evidence "$workspace/discovery-evidence.json" --out "$workspace/directions.json"
```

| Option | What you can select |
| --- | --- |
| `--profile` | Saved discovery answers by stage, such as `A-aspiring`. Existing preferences and stage alone provide no evidence. |
| `--collection` | Numbered interests, ideas and other entries such as `E1`. Style entries inform voice only. |
| `--evidence` | Source slots such as `S1` from `analyze --purpose discovery`. Project reports are rejected. |

For multimedia, create discovery evidence with the [optional tools](#try-real-media-offline)
first. Mark the intended inputs `both` or `discovery` at import and include
`--purpose discovery` during analysis. Recommendations reuse the saved
passages, times, OCR boxes and coverage warnings without reopening media.
Titles and tags are omitted. Disputed observations are shown together.
Only a selected alternative can support a suggestion while the conflict
remains. Corrections are displayed separately.

### How to interpret suggestions

The rules look at the first phrase of each line or observation. A short
phrase with two topic words can suggest a niche. English cues such as
“for beginners” suggest possible audiences. Use “Audience: urban birders”
to name a group explicitly. Style rules look at the first nonblank line
for a question, a numbered step or a short opening of up to eight words.
These simple rules can miss context. Check the cited text before deciding.

Recurring support means at least two sources share wording or a style
pattern. A shared word can connect different ideas without establishing
the entire claim. Identical normalized answers and entries count once.
Repeated speech or frames from one file count once by file fingerprint.
With little evidence, try the follow-up question or add another example.

Rerun reassessment on the newest copy to keep exclusions. Changed support
moves prior decisions into history. A fresh run starts independently.
Private reports include readable selected text. Earlier copies and your
own refinements may retain excluded material. Keep them outside Git.

## Create and edit chapters

Make a private outline from one transcript or one source in a project
evidence report. You can save unfinished work, return without the original
files and export a plain-text list when you have checked the final cut.
The separate `draft` command still creates one chapter per segment.

### From the basil transcript

```bash
work=$(mktemp -d)
.venv/bin/python -m creator_identity chapters create --transcript examples/basil.json --out "$work/outline.json"
.venv/bin/python -m creator_identity chapters review "$work/outline.json"
.venv/bin/python -m creator_identity chapters review "$work/outline.json" --out "$work/reviewed.json"
```

Type `yes` to save the initial suggestions. Review without `--out` only
displays the workspace. In the editable review, enter each line below
after checking the times against the video. The final `yes` saves a copy.

```text
rename 2 Check soil moisture
rename 3 Harvest above the leaves
confirm 1
confirm 2
confirm 3
save
yes
```

```bash
.venv/bin/python -m creator_identity chapters export "$work/reviewed.json" --out "$work/chapters.txt"
```

For this synthetic example enter `110` seconds as the final duration.
Check the preview and type `yes`. Only these lines go into the text file.

```text
00:00 Grow basil indoors
00:45 Check soil moisture
01:30 Harvest above the leaves
```

### From untimed notes or other project evidence

```bash
work=$(mktemp -d)
printf 'Plant seeds\nCheck soil moisture\nHarvest leaves\n' > "$work/notes.txt"
.venv/bin/python -m creator_identity sources import "$work/notes.txt" --out "$work/list.json"
.venv/bin/python -m creator_identity analyze "$work/list.json" --out "$work/project.json"
.venv/bin/python -m creator_identity chapters create --evidence "$work/project.json" --source 1 --out "$work/outline.json"
.venv/bin/python -m creator_identity chapters review "$work/outline.json" --out "$work/reviewed.json"
.venv/bin/python -m creator_identity chapters export "$work/reviewed.json" --out "$work/chapters.txt"
```

Press Enter for the project default and skip both metadata fields. Type
`yes` at each save or analysis prompt. All three starts are unset. You can
keep the outline this way until you have a final video. To simulate a
50-second cut, enter `time 1 0`, `time 2 20`, then `time 3 40` in review.
Enter `confirm 1`, `confirm 2`, `confirm 3`, `save` and `yes` on separate lines.
Enter `50` at export and confirm the preview.

Omit `--source` to choose a numbered slot. Use a project report, never a
discovery report. Each outline contains one timeline. It preserves the
selected passages, IDs, original times or image regions and coverage gaps.
Keep workspaces outside Git and use a private terminal. A file digest
identifies the input bytes but cannot authenticate edits.

### Review controls

| Command | Effect |
| --- | --- |
| `show` | Display chapter numbers and source passage IDs in brackets. |
| `rename 2 New title` | Replace a title without changing its confirmation. |
| `split 1 3` | Start a new chapter before passage ID 3 within chapter 1. |
| `merge 1 2` | Combine neighboring groups using the earlier title and start. |
| `time 2 01:05` | Set a start in whole seconds, MM:SS or HH:MM:SS. |
| `clear 2` | Remove the start. Original passage times remain visible. |
| `confirm 2` or `defer 2` | Confirm the displayed time or leave it for review. |
| `save` | Preview and confirm a new outline, even with incomplete timing. |
| `cancel` or Enter | Leave without saving changes. |

Adjacent passages sharing a case-folded word of at least three characters
after stop-word removal stay together. A topic returning later can start
another group. Equal starts stay together. Check warnings for overlapping
cues and conflicting evidence. A frame supplies visual context only.
Speech times are estimates. Proposed starts round down to whole seconds.
Compare them with the source milliseconds. No times are confirmed by default.

Set times before confirming. Retiming can change the preceding chapter's
length, so both affected chapters need review. Splits and merges also
reopen affected groups. Always choose a new output path.

Export checks [YouTube's chapter requirements](https://support.google.com/youtube/answer/9884579?hl=en).
Confirm at least three titled starts beginning at `00:00` in increasing
order. Each chapter needs at least ten seconds. Supply the actual duration
to check the last one. If validation fails, edit a new copy and retry.
Nothing is uploaded.

## Prepare a video brief

Save a goal before filming, then revisit it as you edit. A brief is private
JSON containing readable text. Use an existing private directory outside
the checkout. These examples use the home directory and fresh filenames.

```bash
.venv/bin/python -m creator_identity brief create --out ~/basil-idea.json
```

At the prompt, try these lines. Pressing Enter on an empty command cancels.

```text
set goal Show how to grow basil indoors
set audience Experienced gardeners
set keywords basil, windowsill
set cta Try planting one pot
save
yes
```

Reopen the saved brief, then compare it with the example profile in a new copy.

```bash
.venv/bin/python -m creator_identity brief review ~/basil-idea.json
.venv/bin/python -m creator_identity brief review ~/basil-idea.json --profile examples/profiles/friendly.json --out ~/basil-cut.json
```

Enter `add profile audience`. Compare the video audience with the profile's
“new gardeners”. Use `choose audience 1` to keep the original choice,
`set audience Balcony gardeners` to correct it or `defer audience` to leave
it open. Type `save` and confirm with `yes`. The profile and first brief
stay unchanged. A pending field can show its previous choice for context.

### Compare project inputs

Create and editable review accept any combination of these optional files.
Use the exact files you selected previously. A changed profile, source list
or evidence report can require starting a fresh brief.

```bash
.venv/bin/python -m creator_identity brief review ~/basil-cut.json \
  --sources ~/sources.json --evidence ~/project.json --chapters ~/outline.json \
  --out ~/basil-final.json
```

- With a [source list](#import-project-sources), use `add title title` for
  the working title or `add tags tags` for existing tags. Only project or
  shared values appear. Keywords remain separate.
- With a [project report](#analyze-and-review-evidence), inspect passages,
  times, image regions and prior decisions. Use a displayed input ID such
  as `add 2 keywords` or `add c1 title` for a report correction. Then use
  the field's own number, for example `choose keywords 1`. Only explicitly
  added candidates are retained. Discovery reports are excluded.
- With a [chapter outline](#create-and-edit-chapters), try `set duration 110`
  for a 110-second edit. Enter actual whole seconds. Timing warnings never
  prevent saving. After trimming, supply the outline again to recheck.
  An independent outline requires you to verify it belongs to this cut.

Use `show` to inspect the brief. Use `clear FIELD` to remove a field and
its alternatives from the new copy. Source fingerprints remain for consistency.
Review without `--out` displays the saved snapshot without reopening inputs.
Briefs never modify drafts, chapters, profiles or video files. The draft
command does not consume a brief yet.

## How drafting works

Use the [synthetic input](examples/basil.json) as a template. Supply one
UTF-8 JSON object with only these fields.

| Field | Expected input |
| --- | --- |
| `generated_at` | A UTC timestamp with seconds, such as `2026-01-15T12:00:00Z`. Fractional seconds and the `+00:00` suffix are also accepted. |
| `segments` | A nonempty array in playback order. Each object contains only `start_seconds` and `text`. |
| `start_seconds` | An integer starting at zero for the first segment and increasing strictly thereafter. |
| `text` | Nonblank transcript text. Line breaks and repeated whitespace become single spaces. |

The first sentence of the first segment supplies the title. The remaining
text of that segment supplies the description. If there is only one sentence,
the description repeats it. Each segment's opening sentence supplies its
chapter label. Titles and labels drop a final period.

The splitter looks for a period, question mark or exclamation mark followed by
whitespace. Abbreviations can give awkward cuts. Review suggestions before use.
Markdown escapes markup in the input. Both formats use the supplied time
and segment starts, so the same input produces the same files on repeat runs.

The draft command exits silently with code 0 on success. Code 2 means invalid arguments,
transcript data or profile data. Code 1 means a read or write error, including
an unreadable profile or an existing destination. A profile error stops drafting.
Check stderr for the reason. Input file contents stay out of error messages.

## Preview a summary request

Use a private terminal. This example uses a synthetic brief and stays
offline. In a new temporary directory, create a brief, then preview it.

```bash
work=$(mktemp -d)
printf 'set goal Teach basil planting\nset duration 90\nsave\nyes\n' | .venv/bin/python -m creator_identity brief create --out "$work/brief.json"
.venv/bin/python -m creator_identity provider preview --brief "$work/brief.json"
```

Enter `goal duration` at the selection prompt. Nothing is preselected.
The CLI prints the exact escaped JSON body, destination, model and size.
Read the whole preview. A passage can contain private details or text that
looks like instructions. The terminal can retain everything displayed.

Supply one `--brief`, one `--evidence` project report, or both. Enter field
names and excerpt numbers separated by spaces, for example `goal 2 8`.
Only confirmed brief values, duration and eligible project text are
available. Text can come from notes, captions, speech or image recognition.
Local source numbers and locations help you check estimates. File metadata,
alternatives, original media and discovery records stay local.

A brief field copied from an observation requires the matching report
to check for conflicts. When a conflict has a correction, confirm it in
the brief. Unresolved or superseded passages are excluded. If the brief
has no recorded link, check the two inputs belong together yourself.

### Optional external summary

**Live verification has not run.** Development uses only synthetic inputs.
Before a live test, obtain separate owner approval of the exact synthetic
payload, model, destination, cost bound and dedicated test identity after
security review. Use a trusted local environment. Supply `OPENAI_API_KEY`
only to that invocation via a secure environment manager. Keep keys out of
arguments, shell history, repository files and other processes. The CLI
cannot verify which account owns a key.

After approval, use `provider summarize --openai` with the same input flags.
The command rebuilds the preview. Enter `edit` to replace the entire
selection, or press Enter to cancel. Only `SEND` approves that displayed
request once. Never pipe automatic confirmations into this command.
Expect one HTTPS POST to `https://api.openai.com/v1/responses` using
[GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
snapshot `gpt-5.4-mini-2026-03-17`. Charges may apply. The request sets
`store` to false. [Provider data controls](https://developers.openai.com/api/docs/guides/your-data)
describe separate abuse monitoring retention.

Limits are 32 KiB of request JSON, 1,024 output tokens, 256 KiB of reply
data, a 30-second transport deadline and 600 summary characters. Sending
requires a main-thread Unix CLI with an available real-time alarm. The
command fails closed when it cannot reserve one. There are no retries or
redirects. A timeout can occur after delivery. Check before trying again.

Review the unverified summary locally. No result is executed or saved.
Refusal, unavailable access, malformed output and network failures leave
[offline drafting](#try-the-basil-example) available. A summary never
changes the brief, chapters, profile or draft.

## Evaluate synthetic trials

[Try the offline evaluation kit](docs/B-015-evaluation.md) to validate a
manual run log, prepare randomized reviewer copies and score paired
drafts. Each case separates first and repeat visits. The sample measures
are simulated. No real performance comparison has been conducted.

## Local checks

```bash
bash tools/validate.sh
```

Full validation runs the workflow tests, CLI tests, Ruff lint and formatting
checks. It runs offline after setup. For a read-only check of repository
tracking and decision history before setup, use
`bash tools/validate.sh --read-only`. See the [workflow](docs/WORKFLOW.md)
for exit codes and approval steps.

### Updating the lock

Maintainers can regenerate the lock from `pyproject.toml` with a separate
installation of uv (tested with 0.13.15). This step needs package index
access. Review the diff, install into a fresh virtual environment and rerun
the example and full validation.

```bash
uv pip compile pyproject.toml --group dev --python-version 3.12 --generate-hashes --only-binary :all: --no-header --no-emit-index-url --output-file requirements.lock
```

## Scope

The current demo uses fixed extraction rules and optional local preferences.
Model-assisted drafting, learning from a channel and YouTube
publishing are possible future integrations. The CLI has no connection to a
channel or publishing service.
