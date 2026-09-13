# Page 49 columns and page 52 introduction

The revised translations and hidden column transcripts were already present, but their audio mappings were missing. Six new British English Daniel recordings now serve all ten affected standard/Easy Read IDs.

- `pg049_sec001`: the reader says “First column.”, then I, We, You, She, He, They; “Second column.”, then am, is, are; “Third column.”, then learning English, sweeping the floor, reading a book, swimming, eating breakfast. The activity instruction is also recorded. The existing letter (e), column words and final dash recordings are retained.
- `pg052_sec001`: the standard introduction matches the user's requested paragraph exactly, including “orally/using sign language and in writing”. Narration speaks the slash as “or”. The Easy Read introduction also includes “using sign language”.

Every short cue has an exact normalized recognition match. The full introduction also matches exactly; Easy Read has the recorded British/American spelling difference “practise”/“practice”. A 150 ms pause after “sign” makes that word distinct in the standard introduction. Installed records retain recognized timestamps, script hashes, the native speech script and an explicit incomplete human-listening flag.

Validation: 72/72 content checks, 33/33 audio unit tests and 3,361/3,361 structural checks passed. Real browser playback selected all 20 table entries and all four introduction entries in both reading modes. All three column cues automatically advanced to the first word of their column. Page 52 highlighted spoken words yellow. The page 49 answer survived narration, Stop, reload and reading-mode changes. Desktop and 390×844 mobile layouts were inspected without horizontal overflow. No browser console errors were observed.

The offline bundle and packaged media inventory are synchronized at version 44. At the end of this initial page 49/52 pass, the wider review had 331 pending audio IDs and 1,283 installed Daniel IDs awaiting human listening review. See FINAL-PAGES.md for the later batch and current counts. Azure Sonia production and human listening acceptance have not been completed.

Repeat production from the repository root:

```sh
node tools/audio/generate-local.mjs --scope content --generate
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope content
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope content --model tiny.en --hash a96abd95fd40273a
node tools/audio/generate-local.mjs --scope content --install
node tools/audio/generate.mjs --sync
python3 tools/sync_offline_content.py
python3 tools/verify_content_audio.py
```

Only proceed to synchronization after installation succeeds. The native generator requires macOS Daniel, ffmpeg and ffprobe. It reuses completed recordings and supports `--id` selection. [content-scope.json](content-scope.json) contains the selected IDs, required phrases and native pause. [content-recordings.json](content-recordings.json) records speech-recognition evidence; [content-verification.json](content-verification.json) binds checks to installed MP3 SHA-256 hashes. [content-browser-verification.json](content-browser-verification.json) records actual playback observations.

The content scope now also covers page 65, page 68 and page 72: 30 clips serve 54 IDs. Practice-list pacing is measured separately; recognition differences in isolated words are recorded without claiming pronunciation acceptance. See [FINAL-PAGES.md](FINAL-PAGES.md).
