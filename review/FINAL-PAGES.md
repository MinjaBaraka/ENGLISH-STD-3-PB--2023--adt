# Pages 62–72: eleven requested corrections

All eleven requests have working text, layout and audio mappings. This pass adds 24 Daniel MP3s for 44 standard/Easy Read IDs and 12 isolated-vowel MP3s for 24 IDs. Existing number and activity-letter recordings are retained and checked. The bundle is version 46.

| Request | Result |
| --- | --- |
| pg062 instruction (a) | Exact requested wording retained in HTML and translations, including “orally or using sign language”; instruction recording is present. |
| pg064 Roman numbers | Recordings begin one, two and three, without “Roman numeral”. |
| pg065 colours | Only the seven speaker labels use participant colours. Dialogue words remain neutral. The complete dialogue now plays; continuing Easy Read lines no longer repeat uncoloured speaker names. |
| pg066 short-vowel row | Seven isolated sounds replace missing/letter-name narration, with symbol timing. |
| pg067 Activity 2(a) long-vowel row | Five sustained isolated sounds with symbol timing. The canonical table and its text IDs remain visible on mobile. |
| pg068 word speed | Both 15-word lists use 116 words per minute, 80% of the normal 145-wpm teaching rate, with 600 ms authored pauses. Measured gaps, after conservative word-boundary padding, are at least 490 ms. |
| pg068 Roman numbers | Existing recordings begin with number names directly. |
| pg068 closing sentences | Four separate stable-ID elements each begin on their own line, including during highlighting. |
| pg069 activity (c) | First recording says the letter c. |
| pg070 activity (d) | First recording says the letter d. |
| pg072 heading | “Activity 5: Oral/signing practice” appears in both modes and has a working recording. |

Validation passed: 234/234 request-specific checks, 342/342 content checks, 35/35 audio unit tests and 3,504/3,504 structural checks. Browser playback selected every vowel in both reading modes and every dialogue entry in both modes. Page 68 word highlighting and closing-line layout were checked during real playback. Desktop and mobile checks found no horizontal page overflow on the changed dialogue and vowel pages. The offline copies and packaged media inventory match the authored resources.

## Vowel sources and limits

The installed macOS Daniel voice does not support the phoneme API, so the IPA headings never enter ordinary text-to-speech. The twelve clips use openly licensed, isolated human reference recordings by Denelson83. Original SHA-1 checks bind the inputs to their published Commons file revisions; installed SHA-256 checks bind the output MP3s. The DRESS vowel uses the verified 2005 recording, because a CDN response returned that revision rather than the current file. One file was obtained from the attribution-preserving InternationalPhoneticAlphabet.org mirror and matched the original Commons checksum exactly.

The textbook prints /e/ for the vowel in bed; the reference sound is [ɛ]. Voiced intervals are trimmed, normalized and adjusted without pitch change to 380 ms for short vowels and 800 ms for long vowels, with pauses around them. [VOWEL-ATTRIBUTION.md](../content/i18n/en-GB/audio/VOWEL-ATTRIBUTION.md) supplies source links, authors, the CC BY-SA 3.0 licence and a description of the adaptations. Attribution is also embedded in the MP3 metadata and included in the package.

**Human listening review remains incomplete.** The source and signal checks for vowels do not certify a teacher's listening assessment. Speech recognition also confuses some isolated practice words: the best full-list results have one word difference in the long-vowel list and three in the short-vowel list. These recordings are provisionally installed on the basis of their authored scripts and measured slower pacing; the report does not claim that every pronunciation passed recognition. Other new dialogue and heading clips passed the content-recognition gate. The wider book has 1,624 narration IDs: 1,351 installed provisionally and 273 awaiting production. Azure Sonia production is still unconfigured.

## Reproduction

```sh
python3 tools/build_narration_manifest.py
node tools/audio/generate.mjs --preview --all
node tools/audio/generate-local.mjs --scope content --generate
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope content
.venv/dash-audio/bin/python tools/audio/recognize_dash.py --scope content --model tiny.en
```

Create the neutral recognition carrier once with the installed Daniel voice, then check the isolated name and practice words. Neither recognizer receives an expected-word prompt.

```sh
say -v Daniel -r 145 -o /tmp/adt-word-context.aiff 'The word is.'
ffmpeg -v error -y -i /tmp/adt-word-context.aiff -af apad=pad_dur=0.25 -ac 1 -ar 16000 .cache/review-audio/content/word-context.wav
.venv/dash-audio/bin/python tools/audio/recognize-practice.py --hash 858d04e0b410c2bd --hash 2e8041f816449e88 --hash 4fbdb5cffd18ec0d
node tools/audio/generate-local.mjs --scope content --install
python3 tools/audio/build-vowels.py --download
node tools/audio/generate.mjs --sync
python3 tools/sync_offline_content.py
python3 tools/verify_final_pages.py
python3 tools/verify_content_audio.py
python3 tools/verify_review.py
```

Stop on any failed generation/install step. The vowel builder requires NumPy and ffmpeg; cached inputs let it run without network access by omitting `--download`. [final-pages-verification.json](final-pages-verification.json), [final-pages-browser-verification.json](final-pages-browser-verification.json), [vowel-recordings.json](vowel-recordings.json) and [content-recordings.json](content-recordings.json) retain detailed evidence and listening-review flags.
