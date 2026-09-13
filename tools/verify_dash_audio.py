#!/usr/bin/env python3
"""Check every answer space against installed speech, timing and offline content."""
from pathlib import Path
from collections import Counter
import hashlib
import json,re
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
def read(file):return json.loads((ROOT/file).read_text())
scope=read('review/dash-scope.json')
records=read('review/dash-recordings.json')
if (ROOT/'review/roman-recordings.json').exists():
    # A later numbering correction can also contain a previously recorded dash.
    records.update({id:r for id,r in read('review/roman-recordings.json').items() if id in scope['textIds']})
audios=read('content/i18n/en-GB/audios.json')
texts=read('content/i18n/en-GB/texts.json')
status=read('content/i18n/en-GB/audio-status.json')
scripts=read('review/narration-scripts.json')
pages=read('content/pages.json')
trees={p['section_id']:html.fromstring((ROOT/p['href']).read_text()) for p in pages}
checks=[]
def check(name,value):
    checks.append({'check':name,'passed':bool(value)})
    if not value:print('FAIL:',name)

check('Whole reading spine audited',scope['scannedSections']==len(pages)==103)
# Check the current HTML as well as the saved scope. Otherwise a newly added
# answer field could be absent from the inventory while every old check passes.
live=[]
blank_pattern=re.compile(r'\[\[blank:[^\]]+\]\]|_{2,}')
for section,tree in trees.items():
    for field in tree.xpath('//*[@id="content"]//textarea|//*[@id="content"]//input[not(@type) or @type="text"]'):
        if section=='pg015_sec001' or field.get('hidden') is not None or field.get('type')=='hidden':continue
        cue=field.getprevious()
        id=cue.get('data-id') if cue is not None else None
        check(section+' live response field has a dash cue',texts.get(id)=='dash')
        live.append((section,'response field',id,1))
    for element in tree.xpath('//*[@id="content"]//*[@data-id]'):
        id=element.get('data-id');count=len(blank_pattern.findall(texts.get(id,'')))
        if count:live.append((section,'sentence blank',id,count))
saved=[(r['section'],r['kind'],r['textId'],r['count']) for r in scope['occurrences']]
check('Saved inventory covers every current answer space',Counter(live)==Counter(saved))
check('Current answer-space count matches audit',sum(r[3] for r in live)==scope['blankCount'])
check('Every scoped recording installed',set(scope['textIds'])<=set(records))
check('No scoped recording remains production-pending',not set(scope['textIds'])&set(status['pendingTextIds']))
for id in scope['textIds']:
    record=records.get(id,{})
    check(id+' recording matches current script',record.get('sourceHash')==scripts[id]['hash'])
    check(id+' mapping and media',audios.get(id)==record.get('filename') and (ROOT/'content/i18n/en-GB/audio'/str(record.get('filename'))).is_file())
    check(id+' British English voice',record.get('voice')=='Daniel' and record.get('language')=='en-GB')
    timing=record.get('wordTimestamps',[])
    check(id+' bounded monotonic highlighting',all(0<=t['start']<=t['end']<=record['duration'] for t in timing) and all(timing[i-1]['start']<=timing[i]['start'] for i in range(1,len(timing))))

for occurrence in scope['occurrences']:
    id=occurrence['textId'];tree=trees[occurrence['section']]
    for variant in [id,id+'_easy_read']:
        record=records.get(variant,{})
        check(variant+' speaks each blank',len(re.findall(r'\bdash\b',record.get('script',''),re.I))==occurrence['count'])
        check(variant+' audible dash verified',record.get('dashVerified',False))
    if occurrence['kind']=='response field':
        cue=tree.xpath('//*[@data-id=$id]',id=id)
        check(id+' cue immediately before answer field',len(cue)==1 and cue[0].getnext() is not None and cue[0].getnext().tag in ['input','textarea'])
    check(occurrence['section']+' preserves inputs during narration',bool(tree.xpath('//script[contains(@src,"preserve-narration-inputs.js")]')))

counts=Counter()
for row in scope['occurrences']:counts[row['section']]+=row['count']
installed_audit_path=ROOT/'review/dash-installed-audio-audit.json'
if installed_audit_path.exists():
    installed_audit=read('review/dash-installed-audio-audit.json')
    check('Independent installed-audio recognition completed',installed_audit.get('complete'))
    for occurrence in scope['occurrences']:
        for id in [occurrence['textId'],occurrence['textId']+'_easy_read']:
            filename=audios.get(id)
            result=installed_audit.get('recordings',{}).get(filename,{})
            check(id+' current MP3 independently says each dash',result.get('passed') and result.get('expectedDashCount')==occurrence['count'] and id in result.get('ids',[]))
    for filename,result in installed_audit.get('recordings',{}).items():
        path=ROOT/'content/i18n/en-GB/audio'/filename
        check(filename+' bytes match independently recognized recording',path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==result.get('sha256'))
failures=sum(not c['passed'] for c in checks)
report={'scannedSections':len(pages),'affectedSections':len(counts),'blankCount':sum(counts.values()),'audioIds':len(scope['textIds']),'distinctClips':len({r['filename'] for r in records.values()}),'checks':checks,'failures':failures,'humanListeningReviewComplete':False}
(ROOT/'review/dash-verification.json').write_text(json.dumps(report,indent=2)+'\n')
lines=['# Whole-book “dash” correction','',f'{len(pages)} reader sections audited; {sum(counts.values())} answer spaces in {len(counts)} sections. {len(records)} standard/Easy Read audio mappings use {report["distinctClips"]} British English recordings.','',f'Automated checks: {len(checks)-failures}/{len(checks)} passed. The spoken dash is checked against the actual MP3 using local speech recognition. Human listening review and the wider Azure production pass remain pending.','', '| Section | Answer spaces | Status |','| --- | ---: | --- |']
for section,count in sorted(counts.items()):lines.append(f'| [{section}](../{section}.html) | {count} | '+('Needs attention' if failures else 'Audio installed; standard and Easy Read checked')+' |')
lines+=['','The exact field IDs and narration IDs are retained in [dash-scope.json](dash-scope.json). Clip provenance, speech-recognition results and display timing are in [dash-recordings.json](dash-recordings.json).','']
if installed_audit_path.exists():
    lines += [f'The independent recheck read {installed_audit["checkedRecordings"]} dash-bearing MP3s directly from the installed reader. All {installed_audit["audioIds"]} standard/Easy Read dash-bearing IDs are covered. SHA-256 checks bind that recognition evidence to the current audio bytes. See [dash-installed-audio-audit.json](dash-installed-audio-audit.json).', '', 'Repeat with `.venv/dash-audio/bin/python tools/audio/audit_installed_dash.py --force`, then `python3 tools/verify_dash_audio.py`. Other scoped recordings provide passage prefixes and suffixes.', '']
(ROOT/'review/DASH.md').write_text('\n'.join(lines))
print(f'{len(checks)-failures}/{len(checks)} dash checks passed; {sum(counts.values())} answer spaces.')
raise SystemExit(bool(failures))
