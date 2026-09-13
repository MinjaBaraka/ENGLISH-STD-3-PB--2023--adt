# Whole-book Roman-number audio correction

All 103 reader sections were audited. The correction covers 157 Roman-numbered entries, 67 activity-letter labels and two introduction entries referring to Standard III and Standards III–VI. Printed wording and numbering are unchanged.

There are 105 currently mapped Daniel British English MP3s for 429 standard/Easy Read IDs. Eleven existing recordings were retained and reverified. Every Roman question/page marker starts with its number name, with no “Roman numeral” announcement. Activity letters retain their letter names; the pronoun “I” is unchanged. The activity `(i)` on pg041 follows `(h)` and remains the letter i.

Number labels have a 450 ms teaching pause. Short activity letters use a slower letter reading followed by the same pause. The pg032 sentence beginning `(ii) Bora …` was also replaced to give both “two” and “dash” clear speech and correct highlight timing.

All 3,478 scope checks passed. The 3,016 dash checks, 554 time checks and 2,382 picture checks also pass. Browser checks on pg015 covered both reading modes, numeral highlights and Stop; pg069 verified the later markers through xii, including the unchanged pronoun “I” in its sentence. The offline HTML/JSON and packaged recordings are synchronized in bundle version 43.

Speech recognition checks the actual MP3s. For short letters that a general recognizer renders as ordinary words, a separate recognition pass prepends only the neutral spoken carrier “The letter is.” No expected letter is supplied. The carrier is never installed or played in the book; timing is mapped back to the original clip. Both recognition text and this method are retained in the recording records. Recognition differences in other words and interpolated intervals remain explicit. **Human listening review is still pending.** This correction does not establish completion of the wider audio release.

Records:

- [roman-scope.json](roman-scope.json): every affected ID, section and context decision.
- [roman-recordings.json](roman-recordings.json): scripts, native speech instructions, MP3 names, timing and recognition provenance.
- [roman-audio-verification.json](roman-audio-verification.json): generation and inherited-recording checks.
- [roman-verification.json](roman-verification.json): whole-book coverage and integration checks.

Repeat production from the repository root with the same local speech/recognition dependencies described in README.md:

```sh
python3 tools/prepare_roman_audio.py
python3 tools/build_narration_manifest.py
node tools/audio/generate.mjs --preview --all
node tools/audio/generate-local.mjs --scope roman --generate
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope roman
.venv/dash-audio/bin/python tools/audio/recognize_labels.py
node tools/audio/generate-local.mjs --scope roman --install
node tools/audio/generate.mjs --sync
python3 tools/sync_offline_content.py
python3 tools/verify_roman_audio.py
python3 tools/verify_dash_audio.py
python3 tools/verify_time_audio.py
python3 tools/verify_review.py
```

The generator supports selected `--id` values and resumes completed clips. If the primary recognizer does not retain a spoken number/dash, run the second cached model for that clip before installation:

```sh
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope roman --model tiny.en --hash CLIP_HASH
```


## Activity-letter follow-up

The installed audio was independently rechecked for all 67 activity-letter labels, covering 124 standard/Easy Read IDs and 50 distinct MP3s. Every recording begins with the correct letter name and none announces “Roman numeral”. The activity c is pronounced “see”; activity i remains “eye” where it follows h. Actual Roman question numbers remain number names.

Five Easy Read instructions had lost their activity labels. Their labels are restored at pg032_n0002, pg050_n0010, pg057_n0002, pg066_n0015 and pg068_n0006. Four replacement clips were generated; the fifth reuses the already correct recording. All five instructions were exercised in real Easy Read playback, including the restored C instruction on pg050. Standalone C playback and highlighting passed in standard and Easy Read modes on pg046.

The same browser checks exposed an input-preservation problem when switching reading modes without reloading. The authored preservation helper now restores original controls at their translated blank markers, even if the active highlighter has split a marker across spans. It reindexes visible words after removing those markers and preserves the original controls and event listeners. Both directions passed on all 35 blank-activity sections (70 transitions). Live switches during a one-blank sentence and a two-blank sentence retained the answers, removed literal markers, and preserved word indexes. Further edits still survived reload.

Evidence is in [letter-installed-audio-audit.json](letter-installed-audio-audit.json) and the activityLetterPass entry in [browser-verification.json](browser-verification.json). SHA-256 checks bind the recognition results to the currently installed MP3 bytes. To repeat the independent check:

```sh
.venv/dash-audio/bin/python tools/audio/audit_installed_letters.py --force
python3 tools/verify_roman_audio.py
```

The activity-letter audit covers the requested label pronunciations. It does not certify all remaining narration: 341 other IDs in the wider review remain production-pending, including pg046_n0003. Human listening acceptance remains outstanding.
