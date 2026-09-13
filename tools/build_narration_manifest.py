#!/usr/bin/env python3
"""Build review narration jobs without synthesizing or changing any recordings."""
import argparse
import json
from pathlib import Path
import re
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
LANG = ROOT / 'content/i18n/en-GB'

def build():
    texts = json.loads((LANG / 'texts.json').read_text())
    changes = json.loads((ROOT / 'review/content-changes.json').read_text())
    changed = set(changes['changedTextIds'])
    inherited_pending = set(changes.get('inheritedPendingAudioIds', []))
    first_readings = {id.removesuffix('_repeat') for id in changes['repeatTextIds']}
    overrides = json.loads((ROOT / 'review/narration-overrides.json').read_text())['entries']
    dash_path = ROOT / 'review/dash-scope.json'
    dash_ids = set(json.loads(dash_path.read_text())['textIds']) if dash_path.exists() else set()
    time_path = ROOT / 'review/time-scope.json'
    time_ids = set(json.loads(time_path.read_text())['textIds']) if time_path.exists() else set()
    roman_path = ROOT / 'review/roman-scope.json'
    roman_ids = set(json.loads(roman_path.read_text())['textIds']) if roman_path.exists() else set()
    picture_path = ROOT / 'review/picture-scope.json'
    picture_ids = set(json.loads(picture_path.read_text())['textIds']) if picture_path.exists() else set()
    review = json.loads((ROOT / 'review/corrections.json').read_text())
    picture_pages = {r['section'] for r in review['rows'] if 'picture' in r['suggestion'].lower()}
    # Explicitly disambiguated activity labels; lower-case (i) here follows (h).
    letter_ids = {'pg041_n0013'}
    entries = {}
    for page in json.loads((ROOT / 'content/pages.json').read_text()):
        tree = html.fromstring((ROOT / page['href']).read_text())
        for element in tree.xpath('//*[@id="content"]//*[@data-id]'):
            base_id = element.get('data-id')
            for id in [base_id, base_id + '_easy_read']:
                if id not in texts:
                    continue
                display = texts[id].replace('\\n', '\n')
                reasons = []
                profile = {}
                if id in changed: reasons.append('revised text or new transcript')
                if id in dash_ids: reasons.append('whole-book dash recording')
                if id in time_ids: reasons.append('restored timetable and clock recording')
                if id in roman_ids: reasons.append('whole-book numbering and activity-label recording')
                if id in picture_ids: reasons.append('whole-book picture-description recording')
                if base_id in inherited_pending: reasons.append('previous revision awaiting corrected audio')
                if base_id in first_readings: reasons.append('first reading at measured teaching pace')
                label = re.match(r'^\s*\(([a-z]|[ivx]+)\)', display)
                bare_roman = re.fullmatch(r'[ivxlcdm]+', display.strip())
                if label:
                    marker = label.group(1)
                    if base_id in letter_ids or (len(marker)==1 and marker not in 'ivx'):
                        profile['label'] = 'letter'
                    else:
                        profile['label'] = 'roman'
                    reasons.append('label pronunciation')
                elif bare_roman and (base_id.endswith('_page') or 'toc-number' in element.get('class','')):
                    profile['label'] = 'roman'; reasons.append('Roman page number')
                if re.search(r'\bStandards? [IVX]+\b', display):
                    profile['romanStandards'] = True
                    reasons.append('Roman standard numbers read as numbers')
                if re.search(r'\[\[blank:|_{2,}', display):
                    reasons.append('say dash for answer blanks')
                if re.search(r'\b\d{1,2}:\d{2}\s*[ap]m\b', display, re.I):
                    reasons.append('natural clock time')
                if page['section_id'] in picture_pages and '_im' in base_id:
                    reasons.append('reviewed image description')
                if base_id in changes['repeatTextIds']:
                    profile['ratePercent'] = -28
                    reasons.append('second reading at 80 percent of teaching pace')
                if base_id.startswith('pg007_n0032'):
                    profile['wordList'] = True; profile['pauseMs'] = 1000
                    reasons.append('listening words with writing pauses')
                if base_id.startswith('pg007_n0033'):
                    profile['sentencePauseMs'] = 1400
                    reasons.append('listening sentences with writing pauses')
                if page['section_id']=='pg023_sec001' and base_id in {f'pg023_n{i:04d}' for i in range(17,23)}:
                    profile['linePauseMs'] = 600; reasons.append('sentence-building column pacing')
                if base_id in {'pg068_n0005','pg068_n0032'}:
                    profile.update(ratePercent=-28,wordList=True,pauseMs=600)
                    reasons.append('slow vowel practice list')
                # Read syllabified spelling as a whole word, without speaking
                # hyphens or isolated letter names. Preserve the displayed spelling.
                if re.fullmatch(r'[A-Za-z]+(?:-[A-Za-z]+)+',display.strip()) and 59 <= int(base_id[2:5]) <= 62:
                    profile['syllableWord'] = display.strip().replace('-','')
                    profile['ratePercent'] = -20
                    reasons.append('British English word pronunciation')
                if re.fullmatch(r'/[^/]+/',display.strip()) and page['section_id'] in {'pg066_sec002','pg067_sec001'}:
                    profile['phoneme'] = display.strip('/ ')
                    reasons.append('pronounce vowel sound')
                custom = overrides.get(id, overrides.get(base_id))
                if custom:
                    profile.update(custom)
                    reasons.append('authored narration override')
                if not reasons:
                    continue
                entry = entries.setdefault(id, {'displayText':display,'sections':[],'reasons':[],'profile':profile})
                if entry['displayText']!=display or entry['profile']!=profile:
                    raise ValueError(f'Conflicting narration instructions for {id}')
                if page['section_id'] not in entry['sections']:entry['sections'].append(page['section_id'])
                entry['reasons']=list(dict.fromkeys(entry['reasons']+reasons))
    return {'version':1,'language':'en-GB','voice':'en-GB-SoniaNeural','defaultRatePercent':-10,'audioFormat':'Audio24Khz96KBitRateMonoMp3','entries':dict(sorted(entries.items()))}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    result=build(); path=ROOT/'review/narration-manifest.json'
    if args.check:
        if not path.exists() or json.loads(path.read_text())!=result:
            raise SystemExit('Narration manifest is stale; run tools/build_narration_manifest.py')
    else:
        path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(f'{len(result["entries"])} narration jobs across {len({p for e in result["entries"].values() for p in e["sections"]})} sections.')
