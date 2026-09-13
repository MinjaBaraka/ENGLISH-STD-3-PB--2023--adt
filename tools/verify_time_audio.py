#!/usr/bin/env python3
"""Verify installed clock clips and the complete Shabani timetable sequence."""
import json,re
from pathlib import Path
from lxml import html
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
scope=read('review/time-scope.json');records=read('review/time-recordings.json')
dash=read('review/dash-recordings.json');audios=read('content/i18n/en-GB/audios.json')
texts=read('content/i18n/en-GB/texts.json')
status=read('content/i18n/en-GB/audio-status.json');scripts=read('review/narration-scripts.json')
recognition=read('review/time-audio-verification.json')
checks=[]
def check(name,value):
    checks.append({'check':name,'passed':bool(value)})
    if not value:print('FAIL:',name)
check('The complete reading spine was audited',scope['scannedSections']==103)
for id in scope['textIds']:
    r=records.get(id,{})
    check(id+' installed and current',audios.get(id)==r.get('filename') and r.get('sourceHash')==scripts[id]['hash'] and id not in status['pendingTextIds'])
    check(id+' audio exists',(ROOT/'content/i18n/en-GB/audio'/str(r.get('filename'))).is_file())
    check(id+' recognized clock times',r.get('clocksVerified',False))
    if r.get('clocks'):
        check(id+' clock tokens have nonzero highlights',all(t['end']>t['start'] for t in r['wordTimestamps'] if re.fullmatch(r'\d{1,2}|[ap]m',t['text'],re.I)))
    check(id+' no leading-zero pronunciation',not re.search(r'\bzero\s+(?:one|two|three|four|five|six|seven|eight|nine)\b',r.get('script','')))
for id in scope['existingDashIds']:
    check(id+' existing dash-and-time clip retained',audios.get(id)==dash[id]['filename'] and id not in status['pendingTextIds'])
    check(id+' existing clock speech verified',id in recognition.get('inheritedClockIds',[]))

for page,count in scope['tableRows'].items():
    tree=html.fromstring((ROOT/(page+'.html')).read_text())
    ids=tree.xpath('//*[@id="content"]//*[@data-id]/@data-id')
    if page=='pg040_sec002':
        rows=tree.xpath('//table//tr')[1:]
        check(page+' seven rows',len(rows)==count)
        for index,row in enumerate(rows,1):
            row_ids=row.xpath('.//*[@data-id]/@data-id')
            check(f'pg040 row {index}: time then activity',len(row_ids)==2 and all(id in audios for id in row_ids) and bool(records[row_ids[0]]['clocks']))
    else:
        row_ids=[f'pg041_n{n:04d}' for n in range(2,12)]
        start=ids.index(row_ids[0])
        check('pg041 all ten timetable rows read once',ids[start:start+10]==row_ids and all(ids.count(id)==1 and id in audios for id in row_ids))
        questions=[f'pg041_audio_question_{n:02d}' for n in range(1,13)]
        check('All twelve questions are recorded after the table',ids[start+10:start+22]==questions and all(id in audios for id in questions))
        check('The picture description does not repeat the timetable',not records['pg041_im003']['clocks'])
        check('Timetable transcripts are available to assistive reading',tree.xpath('//*[@data-id="pg041_n0002"]/parent::*')[0].get('class')=='review-audio-only')
        for id in row_ids:
            marks=tree.xpath('//span[@class="adt-reader-mark" and @data-tts-id=$id]',id=id)
            for suffix,attribute in [('', 'data-word-indices'),('_easy_read','data-word-indices-easy')]:
                tokens=re.findall(r"[^\W_]+(?:[’'-][^\W_]+)*",texts[id+suffix])
                indices=sorted(int(n) for mark in marks for n in mark.get(attribute,'').split(',') if n)
                check(id+suffix+' every spoken word has exactly one visible reader mark',indices==list(range(len(tokens))))
        check('Printed table uses the existing ADT source-image highlight controller',bool(tree.xpath('//figure[contains(@class,"adt-source-highlight")]/div[@class="adt-source-stage"]')))
    check(page+' complete standard and Easy Read playback',all(id in audios and (id+'_easy_read' not in texts or id+'_easy_read' in audios) for id in ids))

failures=sum(not c['passed'] for c in checks)
report={'scannedSections':103,'clockEntries':len(scope['clockEntries']),'tableRows':17,'audioIds':len(records),'distinctClips':len({r['filename'] for r in records.values()}),'checks':checks,'failures':failures,'humanListeningReviewComplete':False}
(ROOT/'review/time-verification.json').write_text(json.dumps(report,indent=2)+'\n')
lines=['# Timetable and clock audio correction','',f'All 17 timetable rows on pg040 and pg041 now have installed British English speech. {len(records)} standard/Easy Read IDs use {report["distinctClips"]} Daniel recordings. The full-spine scan covers {len(scope["clockEntries"])} clock entries across the book.','',f'Automated checks: {len(checks)-failures}/{len(checks)} passed. Recognition checks the hour, minute and am/pm in each new recording. Human listening review remains pending.','', 'The reader previously skipped these entries because corrected audio was pending and unmapped. The time batch now installs the whole pg040/pg041 sequence, including the twelve questions after the timetable. The pg041 image is retained with a short description, followed by each timetable row once.','', '| Section | Clock entries |','| --- | ---: |']
for section in sorted({r['section'] for r in scope['clockEntries']}):lines.append(f'| {section} | {sum(r["section"]==section for r in scope["clockEntries"])} |')
lines+=['','See [time-recordings.json](time-recordings.json) for scripts, recognition results, timings and clip provenance, and [time-scope.json](time-scope.json) for exact IDs.','']
(ROOT/'review/TIMES.md').write_text('\n'.join(lines))
print(f'{len(checks)-failures}/{len(checks)} time checks passed; 17 timetable rows.')
raise SystemExit(bool(failures))
