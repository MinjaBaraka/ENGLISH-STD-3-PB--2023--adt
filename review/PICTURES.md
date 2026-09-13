# Whole-book picture narration

Installed on 10 September 2026 in bundle 41. All 103 reader sections were audited: 167 meaningful images now have 175 picture/scene descriptions, each with standard and Easy Read mappings. The 173 new Daniel British English MP3s serve 348 IDs; two existing timetable-description IDs are retained. No picture recordings remain pending. Human listening review is still pending; automated recognition is not listening acceptance.

Missing audio mappings and the reader’s default-off image preference caused pictures to be skipped. `assets/picture-narration.js` now initializes the supported preference before the compiled runtime starts. It enables descriptions for new readers and preserves explicit existing choices. The user’s current pg043 reader was refreshed to bundle 41, its Describe images setting was confirmed on, and playback was left paused at the first picture.

The audit excludes two decorative rabbit mascots and one hidden duplicate panel. Both covers, the pronoun poster and three previously undescribed panels now have stable description IDs. Composite illustrations retain separate scene descriptions. All image alt text, accessible transcripts and translations are synchronized.

Descriptions precede their related dialogue on pages 18, 19 and 54, and their related text/lyrics on pages 28, 29 and 37. CSS order preserves the authored visual columns. Corrected descriptions include the giraffe calf, page 45 activities, the mother carrying her child to hospital, and more informative descriptions of the butterfly, ant, hare and broccoli. Short summaries of text panels avoid repeating full passages or introducing digit-by-digit time readings.

Verification:

- All 2,382 picture checks passed: identities, transcripts, current audio hashes, files, bounded timing, picture-first order and preference initialization on all 103 pages.
- All 3,341 structural/package checks and 31 audio unit tests passed. Existing dash, time and numbering checks also passed.
- Real pg043 playback included all six pictures before their times/blanks in standard and Easy Read modes. A complete picture clip automatically advanced to its blank and cleared the image marker.
- Real pg018 playback included the three new scene descriptions before their associated dialogue.
- All 48 sections with pictures passed the standard desktop (1280px) and Easy Read mobile (390px) layout sweeps: 175 description nodes, no broken images or horizontal content overflow.
- Offline embedded content and the SCORM inventory were synchronized; direct file-protocol browser testing remains unverified.

Records:

- [picture-scope.json](picture-scope.json): every image, description, exclusion and reading-order relationship.
- [picture-recordings.json](picture-recordings.json): recordings, source hashes, recognized transcripts, timing and review status.
- [picture-verification.json](picture-verification.json): all picture acceptance checks.
- [browser-verification.json](browser-verification.json): observed playback sequences and layout checks.

Repeat production from the repository root:

```sh
python3 tools/prepare_picture_audio.py
python3 tools/build_narration_manifest.py
node tools/audio/generate.mjs --preview --all
node tools/audio/generate-local.mjs --scope picture --generate
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope picture
node tools/audio/generate-local.mjs --scope picture --install
node tools/audio/generate.mjs --sync
python3 tools/sync_offline_content.py
python3 tools/verify_picture_audio.py
python3 tools/verify_review.py
```

Use `--id TEXT_ID` for selected generation; completed cached clips are reused. For unresolved recognition, use `recognize_dash.py --scope picture --model tiny.en --hash HASH` or `recognize_pictures.py --model base.en --hash HASH`. The latter prepends the neutral spoken carrier “Look at the picture.” only during recognition, supplies no expected description, retains both transcripts and shifts timing back to the unchanged production clip. The carrier is never packaged. The installer records recognition differences and interpolation instead of claiming exact transcription or a human listening review.

This pass uses Daniel en-GB at 145 words per minute. Azure Sonia remains the broader plan’s default; Azure credentials and final listening acceptance remain outstanding. The whole-book review still has 341 other narration IDs awaiting production.
