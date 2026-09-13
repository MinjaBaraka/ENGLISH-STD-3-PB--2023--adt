#!/usr/bin/env python3
"""Prepare attributed, isolated vowel recordings; never synthesize IPA as text."""
import argparse
import hashlib
import json
import subprocess
import urllib.request
import urllib.error
import urllib.parse
import time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.cache/review-audio/vowel'
LANG = ROOT / 'content/i18n/en-GB'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--download', action='store_true')
args = parser.parse_args()
CACHE.mkdir(parents=True, exist_ok=True)
sources = json.loads((ROOT / 'review/vowel-sources.json').read_text())['entries']
scripts = json.loads((ROOT / 'review/narration-scripts.json').read_text())
manifest = json.loads((ROOT / 'review/narration-manifest.json').read_text())['entries']
records = {}
credits = ['# Vowel recording attribution', '', 'These isolated vowel recordings are adapted from Wikimedia Commons reference sounds. Each adapted MP3 remains licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Changes: trimmed surrounding silence, adjusted duration without changing pitch, normalized volume, added teaching pauses and converted to MP3. Other textbook content is not covered by this audio licence.', '', 'The textbook uses /e/ for the DRESS vowel (as in bed); its reference recording is [ɛ]. Long vowels retain their sound quality and use a longer sustained duration.', '', '| Adapted file | Printed sound | Source and author |', '| --- | --- | --- |']

def run(*args): return subprocess.check_output(args, stderr=subprocess.PIPE)

for source in sources:
    base = source['baseId']
    original = CACHE / (base + '.ogg')
    if not original.exists():
        if not args.download: raise SystemExit(f'Missing {original}; use --download once.')
        # Use the canonical CDN URL; attribution tracking parameters from the
        # metadata API are unnecessary and prevent ordinary cache reuse.
        url = urllib.parse.urlsplit(source.get('verifiedMirrorUrl', source['sourceUrl']))._replace(query='').geturl()
        request = urllib.request.Request(url, headers={'User-Agent': 'ADTTextbookAudioCorrection/1.0'})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=30) as response: data = response.read()
                break
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == 2: raise
                time.sleep(30)
        if hashlib.sha1(data).hexdigest() != source['sourceSha1']: raise ValueError('Source checksum changed: ' + base)
        original.write_bytes(data)
        time.sleep(3)
    if hashlib.sha1(original.read_bytes()).hexdigest() != source['sourceSha1']: raise ValueError('Invalid source: ' + base)
    samples = np.frombuffer(run('ffmpeg', '-v', 'error', '-i', str(original), '-f', 'f32le', '-ac', '1', '-ar', '24000', '-'), dtype='<f4')
    # Preserve the complete continuous voiced sound; trim only its quiet edges.
    frame = 240
    levels = np.array([np.sqrt(np.mean(samples[i:i+frame]**2)) for i in range(0, len(samples), frame)])
    active = np.flatnonzero(levels > max(float(levels.max()) * .04, .0005))
    if len(active) < 5: raise ValueError('Empty vowel source: ' + base)
    start = max(0, (int(active[0]) - 1) * .01)
    end = min(len(samples)/24000, (int(active[-1]) + 2) * .01)
    target = source['targetSoundDuration']
    factor = (end-start)/target
    filters = [f'atrim=start={start:.4f}:end={end:.4f}', 'asetpts=PTS-STARTPTS']
    while factor > 2: filters.append('atempo=2'); factor /= 2
    while factor < .5: filters.append('atempo=0.5'); factor /= .5
    filters += [f'atempo={factor:.8f}', 'apad', f'atrim=duration={target}', 'loudnorm=I=-20:TP=-3:LRA=7', 'adelay=100', 'apad=pad_dur=0.65']
    configuration = {'source': source, 'filter': ','.join(filters), 'version': 1}
    digest = hashlib.sha256(json.dumps(configuration, sort_keys=True).encode()).hexdigest()[:16]
    filename = f'vowel-reference-{digest}.mp3'
    output = LANG / 'audio' / filename
    run('ffmpeg', '-v', 'error', '-y', '-i', str(original), '-af', configuration['filter'], '-ac', '1', '-ar', '24000', '-b:a', '96k', '-metadata', 'artist='+source['artist'], '-metadata', 'title=IPA '+source['printedPhoneme'], '-metadata', 'copyright=CC BY-SA 3.0', '-metadata', 'comment='+source['sourcePage']+'; adapted duration, volume and pauses; https://creativecommons.org/licenses/by-sa/3.0/', str(output))
    duration = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(output)))
    if not .9 < duration < 2: raise ValueError('Unexpected vowel duration: '+base)
    for id in [base, base+'_easy_read']:
        if manifest[id]['profile']['phoneme'] != source['printedPhoneme']: raise ValueError('Wrong phoneme: '+id)
        # The printed symbol, including any IPA length mark, is one reader token.
        symbol = manifest[id]['displayText'].strip('/')
        records[id] = {'sourceHash': scripts[id]['hash'], 'hash': digest, 'filename': filename, 'duration': duration, 'voice': source['artist'], 'language': 'en-GB', 'provider': 'ipa-reference', 'script': source['printedPhoneme'], 'recordedPhoneme': source['recordedPhoneme'], 'wordTimestamps': [{'text': symbol, 'start': .1, 'end': .1+target}], 'source': source, 'sourceVerified': True, 'installedSha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'verification': 'source-labelled isolated vowel, source checksum and signal bounds checked; human listening review pending', 'timingMethod': 'isolated vowel signal interval', 'listeningReviewed': False}
    credits.append(f"| {filename} | /{source['printedPhoneme']}/ | [{source['sourceTitle']}]({source['sourcePage']}) — {source['artist']} |")
    print(base, source['printedPhoneme'], filename, f'{duration:.2f}s', flush=True)

(ROOT / 'review/vowel-recordings.json').write_text(json.dumps(records, ensure_ascii=False, indent=2)+'\n')
(LANG / 'audio/VOWEL-ATTRIBUTION.md').write_text('\n'.join(credits)+'\n')
print(f'Prepared {len(sources)} isolated sounds for {len(records)} IDs. Human listening review remains pending.')
