# English Standard Three review corrections

The source is **ENGLISH STD 3 MABORESHO KIDOGO.docx**, containing 125 notes across 78 reader sections. The correction pass also applies recurring narration rules throughout the 103-section reading spine.

**The whole-book dash recordings are installed.** The 103-section audit found 189 answer spaces in 35 sections. There are 113 new MP3s using the installed Daniel British English voice, serving 382 standard/Easy Read IDs and the repaired page 49 passage. Speech recognition confirms every spoken dash. Real playback checks preserve answers during highlighting, Stop and reload. See [DASH.md](DASH.md).

The latest independent dash recheck read the 100 dash-bearing MP3s selected by the current audio map and verified the exact dash count in every file. SHA-256 checks bind the evidence to the installed bytes. Both standard and Easy Read browser sweeps retained all 189 fields; real pg043 playback covered its 17-blank passage and the separate picture-answer cue. Repeat with `.venv/dash-audio/bin/python tools/audio/audit_installed_dash.py --force`.

**The whole-book Roman-number correction is installed.** All 157 Roman-numbered entries now use number names directly. The pass also covers 67 activity-letter labels and the Standard III/III–VI references, preserving printed text and the pronoun “I”. See [ROMAN.md](ROMAN.md) for the installed recordings, repeatable production and verification.

The activity-letter follow-up independently checked 50 installed MP3s for all 67 activity labels. Five missing Easy Read labels were restored with four new clips and one reused clip. In-place reading-mode switches now preserve answer controls and their values, including during narration; all 70 transitions across the 35 blank-activity sections passed.

**Whole-book picture narration is installed.** All 167 meaningful images have 175 descriptions in standard and Easy Read modes. There are 173 new recordings serving 348 IDs, plus two retained timetable-description IDs. Image descriptions now default to on for new readers. See [PICTURES.md](PICTURES.md) for the inventory and playback checks.

**Page 49 column announcements and the page 52 introduction are installed.** Six new recordings serve ten standard/Easy Read IDs. Actual playback confirms every column cue precedes its words, and the introduction includes “using sign language”. See [CONTENT.md](CONTENT.md).

**The eleven requested corrections on pages 62–72 are implemented.** The pass restores the full page 65 dialogue, supplies 12 isolated vowel sounds, slows page 68 practice words, and records the final Oral/signing practice heading. Number labels, activity letters, exact instructions, speaker colours and separate closing lines are checked. See [FINAL-PAGES.md](FINAL-PAGES.md).

**The wider audio pass remains incomplete.** The full manifest has 1,624 jobs: 1,327 installed Daniel IDs and 24 isolated-vowel IDs await human listening review, and 273 other IDs await production. The timetable correction adds 84 recordings for 115 IDs; see [TIMES.md](TIMES.md). Azure credentials are absent. The source plan's default remains en-GB-SoniaNeural. A successful structural or recognition check does not establish full release readiness.

## Review records

- [CHECKLIST.md](CHECKLIST.md): every original note, including duplicates.
- [corrections.json](corrections.json): original wording, source reference, resolved sections, affected text IDs and pending recordings.
- [content-changes.json](content-changes.json): revised/new translations and the original pending-audio list.
- [narration-manifest.json](narration-manifest.json): stable IDs, display text, narration profiles, rates, pauses and reasons.
- [narration-scripts.json](narration-scripts.json): generated spoken scripts and content hashes. These expansions do not change printed text.
- [verification.json](verification.json): structural/package checks and release readiness.
- [browser-verification.json](browser-verification.json): desktop, mobile, Easy Read and playback-control observations, including limitations.

The current table of contents places Roman page numbers in `pg003_sec001`, although the review refers to `pg004_sec001`; both sections are accounted for. The `.htm` reference resolves to `pg038_sec003.html`. The printed activity letters are **d** on page 47 and **c** on page 63, verified against the original PDF.

## Audio setup

Requires Node.js 20 or later, Python 3 with `lxml`, and `ffprobe` on PATH. Install the pinned Azure SDK:

```sh
npm ci --prefix tools/audio
```

Copy `.env.example` to `.env.local` and set `SPEECH_KEY` and `SPEECH_REGION` locally. The credentials and intermediate audio cache are excluded from Git. The default voice is **en-GB-SoniaNeural**, with a teaching rate of -10%. Repeated readings use -28%, which is 20% slower than that teaching rate.

## Generate, listen and install

Run these commands from the repository root:

```sh
python3 tools/build_narration_manifest.py
node tools/audio/generate.mjs --preview --all
node tools/audio/generate.mjs --generate --id pg036_im003
```

Preview writes SSML and a script list under `.cache/review-audio/`. Generation writes an MP3 and metadata named with the text ID and script hash. Metadata includes duration, Azure boundary events, display-token timing and listening-review status. Existing clips with matching hashes are retained, so interrupted batches can resume.

Listen to each generated MP3. Compare it with its script and the source note, particularly Roman numbers, activity letters, Shabani, multisyllable words, isolated vowel sounds, repeat cues and pauses. Then accept that specific clip:

```sh
node tools/audio/generate.mjs --accept --id pg036_im003
node tools/audio/generate.mjs --sync
python3 tools/sync_offline_content.py
python3 tools/verify_review.py
```

`--accept` records a listening review; it does not perform one. It requires explicit IDs and cannot accept an entire batch implicitly. `--sync` installs accepted Azure clips and the separately verified Daniel dash, time, numbering, picture and selected content recordings, using filenames that include the script hash. Pending IDs remain unmapped so old recordings cannot narrate revised text. Existing MP3 files remain on disk.

Selected sections and resumable full batches:

```sh
node tools/audio/generate.mjs --generate --section pg007_sec002
node tools/audio/generate.mjs --generate --all
```

Adjust an individual narration profile in `narration-overrides.json`, then rebuild and preview. Entries can set `ratePercent`, `pauseMs`, `wordList`, `sentencePauseMs`, `linePauseMs`, `syllableWord` or `pronunciations`. For example, an entry for `pg062_n0006` can add `"pronunciations": {"important": "ɪmˈpɔːtənt"}` after checking and listening to that pronunciation. Base-ID overrides also apply to its Easy Read variant unless that variant has its own override. Displayed textbook text remains in `texts.json` and HTML.

## Validation and release gate

```sh
node --test tools/audio/speech-plan.test.mjs
python3 tools/build_narration_manifest.py --check
python3 tools/verify_review.py
python3 tools/verify_review.py --require-audio
python3 tools/verify_review.py --release
```

The audio gate must fail while production or human listening review is pending. The dash-specific gate can pass independently using the installed clips and recorded recognition evidence. The release gate also requires the checks in `acceptance.json` to pass with recorded evidence. After production, verify every clip by listening and run full playback sequences with the replacement audio. Confirm generated timing against audible words and clip duration, plus first/second reading order, the twelve Shabani questions, column announcements and picture descriptions.

The browser sweep covered all 78 reviewed sections at 1280×900 in Easy Read and 390×844 in standard mode. No broken content images, literal blank markers or horizontal page overflow were found. Page 49 answers survived narration, reload and Easy Read; correct and incorrect answers were tested. Page 15 word wrapping stayed inline during playback. Navigation, keyboard movement, glossary definitions and independent sign-video playback were exercised.

Playback-layout checks used an isolated local fixture server:

```sh
python3 tools/serve_review_qa.py --legacy-audio-fixture
```

This mode serves existing, uncorrected clips to test the UI. It does not install, accept or validate replacement speech and must never be published. The normal reader does not use fixture audio. Offline embedded HTML/JSON is checked against disk; direct `file://` browser testing was blocked by browser security policy and remains unverified.

The synchronization tool refreshes embedded offline content and the SCORM inventory. The bundle version and offline-preloader references were advanced to 46. Compiled reader bundles, compiled Tailwind CSS, vendored libraries and fonts are unchanged. Signed-video re-recording remains outside this pass.

## Publishing and local cleanup

The user authorized publishing the current corrections. Pushing `main` runs the existing GitHub Pages workflow, which packages the reader HTML, `assets/`, `content/`, `images/` and `imsmanifest.xml`. Review records and production tools remain in GitHub but are excluded from the public reader artifact. Publishing this snapshot does not mark pending recordings or human listening reviews complete.

Generated `.cache/`, `.venv/`, `tools/audio/node_modules/`, Python bytecode and the recognizer's `:memory:.ses` temporary file are excluded from Git and can be removed after validation. Installed MP3s, timing, provenance and verification evidence are retained. Restore the Azure dependency with `npm ci --prefix tools/audio`; recreate the recognition environment using the commands below. Audio preview and generation recreate their caches, and `python3 tools/audio/build-vowels.py --download` restores the licensed vowel sources.

## Repeat the whole-book dash production

Daniel generation requires macOS with the installed `en_GB` voice, `say`, `ffmpeg` and `ffprobe`. Recognition runs locally with pinned Faster Whisper dependencies; its first run downloads the model. No Azure credentials are required for this fallback. Run speech generation where macOS speech services are available; sandboxed `say` can return an empty audio file.

```sh
python3 tools/prepare_dash_audio.py
python3 tools/build_narration_manifest.py
node tools/audio/generate-dash.mjs --generate
python3 -m venv .venv/dash-audio
.venv/dash-audio/bin/pip install -r tools/audio/recognition-requirements.txt
.venv/dash-audio/bin/python tools/audio/recognize_dash.py
node tools/audio/generate-dash.mjs --install
node tools/audio/generate.mjs --preview --all --sync
python3 tools/sync_offline_content.py
python3 tools/verify_dash_audio.py
```

Without `--generate`, the local generator prepares `.cache/review-audio/dash/jobs.json` for preview. `--generate --id TEXT_ID` selects a recording; completed files are reused on later runs. The narrator uses 145 words per minute, a 200 ms pause before each dash and 300 ms after it. Printed blanks and learner answers remain unchanged.

Recognition supplies word timing. It must detect the correct count of literal spoken dashes before installation. Names and ordinary words can differ in automatic transcription; such differences and interpolated timing are explicitly recorded, and human listening remains pending. For a recognition failure, run a second local model for that clip (the checked batch used `tiny.en` for four clips):

```sh
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --model tiny.en --hash CLIP_HASH
node tools/audio/generate-dash.mjs --install
```

Installation chooses the available recognition result that verifies every dash with the fewest other word differences. It never marks human listening complete. The actual generated MP3s, their provenance and installed timing are retained in the bundle and [dash-recordings.json](dash-recordings.json).

The final dash browser pass used the normal QA server (no legacy fixture): all 35 affected sections passed at 1280×900 in standard mode and 390×844 in Easy Read. The mobile sweep found all 189 response fields, no literal markers, no broken content images and no content overflow. Page 39's two filled blanks survived live word highlighting, Stop and reload. Page 49's real prefix–dash–suffix playback preserved all six answers; Easy Read and keyboard movement also passed.

## Timetable and clock production

The time batch restores complete pg040/pg041 playback and remaining clock entries across the reading spine. It retains all existing IDs and printed times. The pg041 table image has a short description, followed by ten accessible row transcripts, then twelve recorded questions. All new recordings are checked against their expected hour, minute and am/pm; other recognition differences remain recorded for human listening review.

```sh
python3 tools/prepare_time_audio.py
python3 tools/build_narration_manifest.py
node tools/audio/generate-local.mjs --scope time --generate
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope time
node tools/audio/generate-local.mjs --scope time --install
node tools/audio/generate.mjs --preview --all --sync
python3 tools/sync_offline_content.py
python3 tools/verify_time_audio.py
```

`--id TEXT_ID` limits generation, and cached clips make the batch resumable. Native clock suffixes are spoken as letter names without changing the pronoun “am”. Highlight timing separates hours, minutes and am/pm even when recognition combines them into a single token. `generate-dash.mjs` remains a compatible entry point to the shared local generator; the existing dash recordings are retained.

Real browser tests covered all seven pg040 time/activity pairs and all ten pg041 rows, the twelve following questions, automatic advancement from the first time to its activity, and Easy Read. The five sections containing clock entries passed the mobile layout sweep.

## Visible pg041 reader marks

The printed timetable is an image, so the native ADT word highlight on its transcript was previously invisible. Pg041 now uses the existing source-image highlight controller and 73 measured word boxes. Each active word appears in the normal ADT yellow on the printed table. Separate index mappings cover Easy Read additions and map “takes part” to printed “participates”. The image, narration IDs and recordings are unchanged.

Regenerate the boxes with `python3 tools/prepare_pg041_highlights.py`, then synchronize offline content. `tools/verify_time_audio.py` checks that every standard and Easy Read word has exactly one visible mark. The map is retained in [pg041-highlight-map.json](pg041-highlight-map.json). Real browser checks covered all ten rows, hours/minutes, activity words, Easy Read, Pause, Stop, reload and 390×844 mobile scaling. The existing pg052 source-image highlighting was also checked.
