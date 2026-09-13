#!/usr/bin/env python3
"""Check whole-spine coverage, installed audio and numeric highlight alignment."""
import json
import re
import hashlib
from pathlib import Path
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
def read(p): return json.loads((ROOT / p).read_text())
scope = read('review/roman-scope.json')
texts = read('content/i18n/en-GB/texts.json')
audios = read('content/i18n/en-GB/audios.json')
status = read('content/i18n/en-GB/audio-status.json')
scripts = read('review/narration-scripts.json')
manifest = read('review/narration-manifest.json')['entries']
verified = read('review/roman-audio-verification.json')
timings = read('content/i18n/en-GB/timecode/timecode_output.json')
records = {}
for batch in ['dash','time','roman']:
    records.update(read(f'review/{batch}-recordings.json'))
checks = []
def check(name, passed):
    checks.append({'check': name, 'passed': bool(passed)})
    if not passed: print('FAIL:', name)

pages = read('content/pages.json')
check('All 103 reader sections audited', scope['scannedSections'] == len(pages) == 103)
expected = set()
for page in pages:
    tree = html.fromstring((ROOT/page['href']).read_text())
    for el in tree.xpath('//*[@id="content"]//*[@data-id]'):
        id = el.get('data-id'); text = texts[id]
        numbered = re.match(r'^\s*\((?:[a-z]|[ivx]+)\)',text)
        page_number = re.fullmatch('[ivxlcdm]+',text.strip()) and (id.endswith('_page') or 'toc-number' in el.get('class',''))
        reference = re.search(r'\bStandards? [IVX]+\b',text)
        if numbered or page_number or reference: expected.add((page['section_id'],id))
check('Every printed numbered/lettered entry is covered', expected == {(e['section'],e['textId']) for e in scope['entries']})
check('No recognition failures', not verified['failures'])
check('Previously corrected recordings reverified', set(verified['inheritedLabelIds']) == set(scope['existingIds']))
for id in scope['textIds'] + scope['existingIds']:
    record = records.get(id,{})
    check(id+' current real recording installed', audios.get(id) == record.get('filename') and record.get('sourceHash') == scripts[id]['hash'] and id not in status['pendingTextIds'])
    check(id+' MP3 exists', (ROOT/'content/i18n/en-GB/audio'/str(record.get('filename'))).is_file())
    check(id+' no Roman numeral announcement', not re.search(r'\broman\b|\bnumeral\b',record.get('recognizedText',''),re.I))
    check(id+' script preserves pronoun I', len(re.findall(r'\bI\b',texts[id])) == len(re.findall(r'\bI\b',scripts[id]['script'])))
    ts = timings.get(id,{}).get('timecodes',[None,{}])[1].get('word_timestamps',[])
    check(id+' timing matches installed recording', ts == record.get('wordTimestamps'))
    check(id+' every token is within clip duration', bool(ts) and all(0<=w['start']<=w['end']<=record['duration'] for w in ts))
    if manifest[id]['profile'].get('label') == 'roman':
        printed = re.match(r'^\s*\(?([ivxlcdm]+)',texts[id]).group(1)
        check(id+' numeral retains its highlight', ts and ts[0]['text']==printed and ts[0]['end']>ts[0]['start'])
for entry in scope['entries']:
    check(entry['textId']+' printed text unchanged', texts[entry['textId']]==entry['printedText'])
    if entry['kind']=='letter':
        marker=re.match(r'^\s*\(([a-z])\)',entry['printedText']).group(1)
        for id in entry['variants']:
            check(id+' retains the activity letter in both reading modes',
                bool(re.match(r'^\s*\('+marker+r'\)',texts[id])) and manifest[id]['profile'].get('label')=='letter')
check('Page 41 activity i remains a letter', manifest['pg041_n0013']['profile']['label']=='letter')
letter_audit_path=ROOT/'review/letter-installed-audio-audit.json'
if letter_audit_path.exists():
    letter_audit=read('review/letter-installed-audio-audit.json')
    check('Independent activity-letter audio audit completed',letter_audit.get('complete'))
    for entry in scope['entries']:
        if entry['kind']!='letter':continue
        marker=re.match(r'^\s*\(([a-z])\)',entry['printedText']).group(1)
        for id in entry['variants']:
            result=letter_audit.get('recordings',{}).get(audios.get(id),{})
            check(id+' installed audio says its activity letter',result.get('passed') and result.get('expectedLetter')==marker and id in result.get('ids',[]))
    for filename,result in letter_audit.get('recordings',{}).items():
        path=ROOT/'content/i18n/en-GB/audio'/filename
        check(filename+' bytes match independently recognized letter recording',path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==result.get('sha256'))

failures=sum(not c['passed'] for c in checks)
report={'scannedSections':len(pages),'romanEntries':sum(e['kind']=='roman' for e in scope['entries']),
        'letterEntries':sum(e['kind']=='letter' for e in scope['entries']),
        'referenceEntries':sum(e['kind']=='standard-reference' for e in scope['entries']),
        'recordedIds':len(scope['textIds'])+len(scope['existingIds']),
        'newClips':len({r['filename'] for r in read('review/roman-recordings.json').values()}),
        'checks':checks,'failures':failures,'humanListeningReviewComplete':False}
(ROOT/'review/roman-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'{len(checks)-failures}/{len(checks)} numbering checks passed; {report["romanEntries"]} Roman entries; {report["letterEntries"]} activity labels.')
raise SystemExit(bool(failures))
