# Whole-book “dash” correction

103 reader sections audited; 189 answer spaces in 35 sections. 382 standard/Easy Read audio mappings use 113 British English recordings.

Automated checks: 3016/3016 passed. The spoken dash is checked against the actual MP3 using local speech recognition. Human listening review and the wider Azure production pass remain pending.

| Section | Answer spaces | Status |
| --- | ---: | --- |
| [pg007_sec002](../pg007_sec002.html) | 2 | Audio installed; standard and Easy Read checked |
| [pg009_sec001](../pg009_sec001.html) | 12 | Audio installed; standard and Easy Read checked |
| [pg010_sec001](../pg010_sec001.html) | 9 | Audio installed; standard and Easy Read checked |
| [pg011_sec001](../pg011_sec001.html) | 9 | Audio installed; standard and Easy Read checked |
| [pg012_sec001](../pg012_sec001.html) | 5 | Audio installed; standard and Easy Read checked |
| [pg020_sec001](../pg020_sec001.html) | 1 | Audio installed; standard and Easy Read checked |
| [pg021_sec001](../pg021_sec001.html) | 9 | Audio installed; standard and Easy Read checked |
| [pg023_sec001](../pg023_sec001.html) | 2 | Audio installed; standard and Easy Read checked |
| [pg024_sec001](../pg024_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg025_sec001](../pg025_sec001.html) | 10 | Audio installed; standard and Easy Read checked |
| [pg028_sec001](../pg028_sec001.html) | 7 | Audio installed; standard and Easy Read checked |
| [pg031_sec001](../pg031_sec001.html) | 3 | Audio installed; standard and Easy Read checked |
| [pg032_sec001](../pg032_sec001.html) | 4 | Audio installed; standard and Easy Read checked |
| [pg032_sec002](../pg032_sec002.html) | 2 | Audio installed; standard and Easy Read checked |
| [pg033_sec001](../pg033_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg034_sec001](../pg034_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg035_sec002](../pg035_sec002.html) | 4 | Audio installed; standard and Easy Read checked |
| [pg038_sec002](../pg038_sec002.html) | 4 | Audio installed; standard and Easy Read checked |
| [pg039_sec002](../pg039_sec002.html) | 8 | Audio installed; standard and Easy Read checked |
| [pg040_sec001](../pg040_sec001.html) | 4 | Audio installed; standard and Easy Read checked |
| [pg042_sec001](../pg042_sec001.html) | 5 | Audio installed; standard and Easy Read checked |
| [pg043_sec001](../pg043_sec001.html) | 5 | Audio installed; standard and Easy Read checked |
| [pg043_sec002](../pg043_sec002.html) | 17 | Audio installed; standard and Easy Read checked |
| [pg044_sec002](../pg044_sec002.html) | 2 | Audio installed; standard and Easy Read checked |
| [pg045_sec001](../pg045_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg046_sec001](../pg046_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg047_sec001](../pg047_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg048_sec001](../pg048_sec001.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg049_sec001](../pg049_sec001.html) | 1 | Audio installed; standard and Easy Read checked |
| [pg049_sec002](../pg049_sec002.html) | 6 | Audio installed; standard and Easy Read checked |
| [pg051_sec001](../pg051_sec001.html) | 3 | Audio installed; standard and Easy Read checked |
| [pg054_sec002](../pg054_sec002.html) | 2 | Audio installed; standard and Easy Read checked |
| [pg057_sec001](../pg057_sec001.html) | 4 | Audio installed; standard and Easy Read checked |
| [pg057_sec002](../pg057_sec002.html) | 1 | Audio installed; standard and Easy Read checked |
| [pg063_sec001](../pg063_sec001.html) | 6 | Audio installed; standard and Easy Read checked |

The exact field IDs and narration IDs are retained in [dash-scope.json](dash-scope.json). Clip provenance, speech-recognition results and display timing are in [dash-recordings.json](dash-recordings.json).

The independent recheck read 100 dash-bearing MP3s directly from the installed reader. All 356 standard/Easy Read dash-bearing IDs are covered. SHA-256 checks bind that recognition evidence to the current audio bytes. See [dash-installed-audio-audit.json](dash-installed-audio-audit.json).

Repeat with `.venv/dash-audio/bin/python tools/audio/audit_installed_dash.py --force`, then `python3 tools/verify_dash_audio.py`. Other scoped recordings provide passage prefixes and suffixes.
