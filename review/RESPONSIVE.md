# Responsive reader controls

The English book now uses the compact mobile navigation and accessibility drawer shown in the [Writing Standard One reference](https://adolfalfred.github.io/Writing-Pupil-s-Book-Standard-1-adt/index.html).

Below 768 px, the dock shows Contents, previous/next page controls, the page counter, and a grid button. The grid opens a bottom drawer with Glossary, Text to speech, Sign language, Language, and Settings. At 425 × 1027, the drawer is 425 × 356 px and the dock is 60 px high. Desktop controls return at 768 px.

`assets/mobile-reader.js` and `assets/mobile-reader.css` adapt the existing controls. Feature buttons call the original runtime handlers in the same user gesture. They do not replace audio/video playback handlers or compiled runtime files. The drawer supports keyboard focus wrapping, Escape, backdrop dismissal, and dragging down to close. Existing feature panels fit the viewport and have mobile close buttons.

The audio toolbar stays above the dock and any Submit control. At 320 px its controls use two rows, with touch targets at least 44 px high. The sign-video positioning helper reserves space for the visible controls and reduces the player height in short viewports without cropping the signer or restarting playback.

All 103 HTML pages load the shared assets. Bundle version 47 refreshes the embedded offline pages/configuration, and the SCORM inventory includes the new CSS and JavaScript. The synchronization tool retains them on future runs.

## Verification — 13 September 2026

- Navigation measured at widths 320, 390, 425, 767, 768, 1024, and 1440 px: no horizontal overflow; mobile navigation targets are 44 × 44 px.
- Drawer layout compared directly with the reference at 425 × 1027. Keyboard wrapping, Escape/focus return, drag-to-close, and an open-drawer resize to desktop passed.
- Contents, Glossary, Language, and Settings opened through the actual controls. Next/previous navigation advanced to reader page 2 and returned to page 1.
- Real TTS and sign-video playback on `pg043_sec001.html` worked in both starting orders. Pausing/stopping TTS left the video running; pausing/closing the video left TTS running.
- With both media playing, layouts at 320 × 568, 425 × 1027, and 767 × 400 had no horizontal overflow. The sign player remained above the audio controls, and the audio toolbar remained above Submit. Resizing preserved playback.
- JavaScript syntax checks and all 3,504 existing structural checks passed. No browser console errors were observed during the mobile checks.

Repeat the package checks with `python3 tools/sync_offline_content.py`, `node --check assets/mobile-reader.js`, `node --check assets/sign-language-video.js`, and `python3 tools/verify_review.py` (requires `lxml`). Use a real browser for the interactive and simultaneous-playback checks.
