#!/usr/bin/env python3
"""Validate review content, narration wiring, package integrity and checklist."""
import argparse
from collections import Counter
from pathlib import Path
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from lxml import html
from build_narration_manifest import build

ROOT=Path(__file__).resolve().parents[1]
LANG=ROOT/'content/i18n/en-GB'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--require-audio',action='store_true',help='Fail release validation until every recording is generated and reviewed.')
parser.add_argument('--release',action='store_true',help='Require audio completion and all recorded acceptance checks.')
args=parser.parse_args()
checks=[]
def check(name,condition):
    checks.append({'check':name,'passed':bool(condition)})
    if not condition:print('FAIL:',name)
def read(p):return json.loads((ROOT/p).read_text())
texts=read('content/i18n/en-GB/texts.json');audios=read('content/i18n/en-GB/audios.json');status=read('content/i18n/en-GB/audio-status.json')
manifest=read('review/narration-manifest.json');review=read('review/corrections.json');changes=read('review/content-changes.json');timings=read('content/i18n/en-GB/timecode/timecode_output.json')
pages=read('content/pages.json');trees={p['section_id']:html.fromstring((ROOT/p['href']).read_text()) for p in pages}
check('All 125 source notes retained',len(review['rows'])==125)
check('Narration manifest matches current content',manifest==build())
check('Reading spine retains 103 sections',len(pages)==103)
for index,page in enumerate(pages,1):
    tree=trees[page['section_id']]
    check(page['section_id']+' navigation identity',tree.xpath('//meta[@name="title-id"]/@content')==[page['section_id']] and tree.xpath('//meta[@name="page-section-id"]/@content')==[str(index)])
    ids=tree.xpath('//*[@id="content"]//*[@data-id]/@data-id')
    check(page['section_id']+' text IDs resolve',all(id in texts for id in ids))
    check(page['section_id']+' local asset references',all((ROOT/url.split('?')[0]).is_file() for url in tree.xpath('//*[@src]/@src|//link[@href]/@href') if not re.match(r'^(https?:|data:|#)',url)))
    for e in tree.xpath('//*[@id="content"]//*[@data-id]'):
        id=e.get('data-id')
        if id in changes['changedTextIds']:
            fallback=e.get('alt','') if e.tag=='img' else e.text_content()
            check(id+' fallback matches translation',re.sub(r'\s+',' ',fallback).strip()==re.sub(r'\s+',' ',texts[id]).strip())

check('All mapped MP3s exist',all((LANG/'audio'/name).is_file() for name in audios.values()))
check('Pending recordings are not mapped to stale audio',not set(status['pendingTextIds'])&set(audios))
provisional=set(status.get('provisionalTextIds',[]))
check('Every narration job has a production status',set(manifest['entries'])==set(status['pendingTextIds'])|set(status['readyTextIds'])|provisional)
check('Legacy pending list matches narration status',read('content/i18n/en-GB/media-pending.json')['audioTextIds']==status['pendingTextIds'])

tree=trees['pg049_sec002'];fields=tree.xpath('//input[@data-activity-item]')
check('Page 49 has six explicit fields outside translated text',len(fields)==6 and all(not e.xpath('ancestor::*[@data-id]') for e in fields))
check('Page 49 stable input and persistence IDs', [e.get('data-activity-item') for e in fields]==[f'item-{i}' for i in range(1,7)] and all(e.get('data-aria-id') for e in fields))
check('Page 49 no literal blank markers',not tree.xpath('//*[@id="content"]')[0].xpath('.//*[contains(text(),"[[blank:")]'))
source=(ROOT/'pg049_sec002.html').read_text();answers=json.loads(re.search(r'window.correctAnswers\s*=\s*(\{.*?\})',source).group(1))
check('Page 49 answer key',list(answers.values())==['eating','cooking','sitting','watching','playing','working'])
check('Page 15 no block rule on word descendants','.oral-page .space-y-4 p span { display:block; }' not in (ROOT/'pg015_sec001.html').read_text())
check('Page 68 four separately translated sentences',len(trees['pg068_sec001'].xpath('//*[contains(concat(" ",@class," ")," review-sentence-line ")]'))==4)
check('Page 65 seven speaker labels coloured',len(trees['pg065_sec001'].xpath('//*[contains(concat(" ",@class," ")," review-speaker ")]'))==7)

for base in changes['repeatTextIds']:
    original=base.removesuffix('_repeat');entry=manifest['entries'][base];page=entry['sections'][0]
    ids=trees[page].xpath('//*[@id="content"]//*[@data-id]/@data-id')
    start=ids.index(original)
    check(base+' follows cue once',ids[start:start+3]==[original,original+'_again',base] and ids.count(base)==1 and entry['profile']['ratePercent']==-28)
    check(base+' first reading uses the same narrator',original in manifest['entries'] and manifest['entries'][original]['profile'].get('ratePercent',manifest['defaultRatePercent'])==-10)
    check(base+' repeats the same text in both reading modes',texts[original]==texts[base] and texts[original+'_easy_read']==texts[base+'_easy_read'])
check('Both page 12 stories are repeated',sum(id.startswith('pg012') for id in changes['repeatTextIds'])==2)
ids=trees['pg020_sec001'].xpath('//*[@id="content"]//*[@data-id]/@data-id')
check('Page 20 instruction before dialogue once',ids.count('pg020_n0007')==1 and ids.index('pg020_n0007')<ids.index('pg020_n0024'))
check('Page 26 song transcript present','pg026_song_narration' in trees['pg026_sec003'].xpath('//*[@data-id]/@data-id'))
ids=trees['pg041_sec001'].xpath('//*[@id="content"]//*[@data-id]/@data-id');start=ids.index('pg041_n0011')+1
check('Twelve audio-only questions follow the timetable',ids[start:start+12]==[f'pg041_audio_question_{i:02d}' for i in range(1,13)])
for page in ['pg052_sec002','pg053_sec001','pg055_sec002','pg056_sec001','pg057_sec001']:
    for caption in trees[page].xpath('//figcaption'):
        ids=caption.xpath('.//*[@data-id]/@data-id')
        check(page+' scene before dialogue',not ids or '_im' in ids[0])
for i in range(1,7):
    images=['pg036_im003','pg036_im004','pg036_im005','pg036_im006','pg036_im008','pg036_im007'];captions=['pg036_n0005','pg036_n0008','pg036_n0011','pg036_n0014','pg036_n0017','pg036_n0020']
    ids=trees['pg036_sec001'].xpath('//*[@data-id]/@data-id');check(f'Page 36 image {i} before sentence',ids.index(images[i-1])<ids.index(captions[i-1]))

preloader=(ROOT/'assets/offline-preloader.js').read_text();start=preloader.index('  var INLINE = ')+len('  var INLINE = ');end=preloader.index(';\n  var BASE_DIR = ',start);inline=json.loads(preloader[start:end])
for key,value in inline.items():
    file=ROOT/key.removeprefix('./')
    if file.suffix=='.json':check(key+' offline copy',json.loads(file.read_text())==value)
    elif file.suffix=='.html':check(key+' offline copy',file.read_text()==value)
package=ET.fromstring((ROOT/'imsmanifest.xml').read_text());files={e.get('href') for e in package.iter() if e.tag.endswith('}file')}
check('New runtime resources included in SCORM',{'assets/review-fixes.css','assets/review-narration.js','assets/preserve-narration-inputs.js','content/i18n/en-GB/audio-status.json','images/pg005_director_general_signature.jpg','images/pg036_daily_routines_dialogues_review.png'}<=files)
check('All packaged files exist',all((ROOT/f).is_file() for f in files))
durations={}
for id,value in timings.items():
    ts=value['timecodes'][1]['word_timestamps']
    check(id+' monotonic word timing',all(t['start']>=0 and t['end']>=t['start'] for t in ts) and all(ts[i]['start']>=ts[i-1]['start'] for i in range(1,len(ts))))
    if id in status['readyTextIds'] or id in provisional:
        if audios[id] not in durations:
            durations[audios[id]]=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(LANG/'audio'/audios[id])],text=True).strip())
        duration=durations[audios[id]]
        check(id+' timing inside recording',all(t['end']<=duration for t in ts))

failures=sum(not c['passed'] for c in checks)
acceptance=read('review/acceptance.json')['checks']
release_ready=not failures and not status['pendingTextIds'] and not provisional and all(c['passed'] for c in acceptance.values())
report={'structuralChecks':checks,'structuralFailures':failures,'audio':{'ready':len(status['readyTextIds']),'pending':len(status['pendingTextIds']),'workingRecognitionVerified':len(provisional),'listeningReviewComplete':not status['pendingTextIds'] and not provisional},'acceptance':acceptance,'releaseReady':release_ready}
(ROOT/'review/verification.json').write_text(json.dumps(report,indent=2)+'\n')

for row in review['rows']:
    sections=[row['section']]
    if row['number']==1:
        sections=['pg003_sec001','pg004_sec001']
        row['notes']=list(dict.fromkeys(row['notes']+['The current table of contents spans two sections. Roman page numbers v and vi are in pg003_sec001, so that section is corrected too.']))
    row['affectedSections']=sections
    candidates={id:e for id,e in manifest['entries'].items() if any(s in e['sections'] for s in sections)}
    suggestion=row['suggestion'].lower()
    if row['number']==1:
        selected=[id for id,e in candidates.items() if e['profile'].get('label')=='roman']
    elif 'letter (' in suggestion or 'letter (g)' in suggestion:
        selected=[id for id,e in candidates.items() if e['profile'].get('label')=='letter']
    elif 'roman' in suggestion or 'audio should say the numbers' in suggestion:
        selected=[id for id,e in candidates.items() if e['profile'].get('label')=='roman']
    elif 'dash' in suggestion:
        selected=[id for id,e in candidates.items() if 'dash'==e['displayText'] or '[[blank:' in e['displayText'] or re.search(r'_{2,}',e['displayText'])]
    elif 'time properly' in suggestion:
        selected=[id for id,e in candidates.items() if 'natural clock time' in e['reasons']]
    elif row['number'] in [3,4]:
        prefix='pg007_n0032' if row['number']==3 else 'pg007_n0033'
        selected=[id for id in candidates if id.startswith(prefix)]
    elif row['number'] in [6,32]:
        selected=[id for id,e in candidates.items() if 'first reading at measured teaching pace' in e['reasons'] or '_again' in id or '_repeat' in id]
    elif row['number']==62:selected=[id for id in candidates if id.startswith('pg041_audio_question_')]
    elif 'picture' in suggestion and not row['number'] in [47,104,106]:
        selected=[id for id in candidates if '_im' in id]
    else:selected=list(candidates)
    row['textIds']=selected or trees[row['section']].xpath('//*[@id="content"]//*[@data-id]/@data-id')
    row['pendingAudioIds']=[id for id in status['pendingTextIds'] if id in row['textIds']]
    row['provisionalAudioIds']=[id for id in sorted(provisional) if id in row['textIds']]
    row['verification']='content-and-wiring-checked; audio-pending' if row['pendingAudioIds'] else 'content-and-wiring-checked'
    if row['provisionalAudioIds']:row['verification']+='; working-audio-technical-checks-recorded; listening-review-pending'
    if row['section']=='pg047_sec001' and 'letter (c)' in row['suggestion']:
        row['notes']=list(dict.fromkeys(row['notes']+['The original PDF and visible activity label are (d); pronounce d as a letter and preserve the printed label.']))
    if row['section']=='pg063_sec002' and 'letter (d)' in row['suggestion']:
        row['notes']=list(dict.fromkeys(row['notes']+['The original PDF and visible activity label are (c); pronounce c as a letter and preserve the printed label.']))
    if failures:row['verification']='structural-checks-failed'
(ROOT/'review/corrections.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
lines=['# September review correction checklist','',f'125 original notes. Structural checks: {len(checks)-failures}/{len(checks)} passed. Audio: {len(status["readyTextIds"])} listening-reviewed IDs; {len(provisional)} working audio IDs with technical checks recorded; {len(status["pendingTextIds"])} await production.','', 'The whole-book dash recordings work with the local British English voice. Full audio acceptance remains incomplete until listening review and the remaining production work are complete.','', '| Note | Section | Suggestion | Status |','| --- | --- | --- | --- |']
for row in review['rows']:
    suggestion=' '.join(row['suggestion'].split()).replace('|','\\|')
    state='Prepared; audio pending' if row['pendingAudioIds'] else 'Content checked'
    if row['provisionalAudioIds']:state+='; Audio working, listening review pending'
    if failures:state='Checks need attention'
    lines.append(f'| {row["number"]} | {row["section"]} | {suggestion} | {state} |')
lines+=['','General comments apply across the reading spine. Exact affected text IDs, duplicate notes and reference corrections are retained in corrections.json.','']
(ROOT/'review/CHECKLIST.md').write_text('\n'.join(lines))
print(f'{len(checks)-failures}/{len(checks)} structural checks passed; {len(status["pendingTextIds"])} recordings pending.')
if failures or (args.require_audio and (status['pendingTextIds'] or provisional)) or (args.release and not release_ready):raise SystemExit(1)
