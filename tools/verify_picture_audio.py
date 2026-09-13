#!/usr/bin/env python3
"""Verify all picture descriptions, media, reading order and reader defaults."""
import json
from pathlib import Path
from lxml import html
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
scope=read('review/picture-scope.json');pages=read('content/pages.json')
texts=read('content/i18n/en-GB/texts.json');audios=read('content/i18n/en-GB/audios.json')
scripts=read('review/narration-scripts.json');status=read('content/i18n/en-GB/audio-status.json')
records={**read('review/time-recordings.json'),**read('review/picture-recordings.json')}
trees={p['section_id']:html.fromstring((ROOT/p['href']).read_text()) for p in pages}
checks=[]
def check(name,result):
    checks.append({'check':name,'passed':bool(result)})
    if not result:print('FAIL:',name)
check('All 103 sections audited',scope['scannedSections']==len(pages)==103)
check('All 170 images accounted for',sum(len(t.xpath('//*[@id="content"]//img')) for t in trees.values())==scope['imageCount']==len(scope['entries'])+len(scope['excluded']))
check('Every image visually reviewed',scope['visuallyReviewed'])
for e in scope['entries']:
    tree=trees[e['section']];images=tree.xpath('//*[@id="content"]//img[@src=$src]',src=e['source'])
    check(e['source']+' present once',len(images)==1)
    im=images[0]
    actual=[im.get('data-id')] if im.get('data-id') else im.get('data-description-ids','').split()
    check(e['source']+' description identity',actual==e['descriptionIds'])
    for id in e['descriptionIds']:
        nodes=tree.xpath('//*[@data-id=$id]',id=id)
        check(id+' occurs once with descriptive text',len(nodes)==1 and bool(texts.get(id)))
        if nodes[0].tag=='img':check(id+' alt text synchronized',nodes[0].get('alt')==texts[id])
        else:check(id+' accessible transcript synchronized',nodes[0].text_content()==texts[id])
        for variant in [id,id+'_easy_read']:
            r=records.get(variant,{})
            check(variant+' current audio installed',variant in texts and audios.get(variant)==r.get('filename') and r.get('sourceHash')==scripts[variant]['hash'] and variant not in status['pendingTextIds'])
            check(variant+' MP3 exists',(ROOT/'content/i18n/en-GB/audio'/str(r.get('filename'))).is_file())
            check(variant+' recognition checked',r.get('pictureContentVerified') or variant in scope['existingIds'])
            check(variant+' timing within clip',bool(r.get('wordTimestamps')) and all(0<=w['start']<=w['end']<=r['duration'] for w in r.get('wordTimestamps',[])))
for e in scope['excluded']:
    im=trees[e['section']].xpath('//img[@src=$src]',src=e['source'])[0]
    check(e['source']+' excluded only as declared decorative/hidden duplicate',im.get('aria-hidden')=='true' and not im.get('data-id'))
for pair in scope['readingOrder']:
    ids=trees[pair['section']].xpath('//*[@id="content"]//*[@data-id]/@data-id')
    check(pair['descriptionId']+' precedes associated content',ids.index(pair['descriptionId'])<ids.index(pair['beforeId']))
for page,pairs in {
 'pg018_sec001':[('pg018_im_siblings_intro','pg018_n0009'),('pg018_im_siblings_together','pg018_n0017'),('pg018_im_friends','pg018_n0020')],
 'pg019_sec001':[('pg019_im003','pg019_n0004'),('pg019_im004','pg019_n0008')],
 'pg028_sec001':[('pg028_im003','pg028_n0002')],
 'pg029_sec002':[('pg029_im003','pg029_n0019')],
 'pg037_sec001':[('pg037_im005','pg037_n0011'),('pg037_im007','pg037_n0018'),('pg037_im009','pg037_n0024')],
 'pg054_sec001':[('pg054_im003','pg054_n0004')],
 'pg043_sec001':[('pg043_im003','pg043_n0011'),*[(f'pg043_im{n+3:03d}',f'pg043_sec001_blank_{n:02d}') for n in range(1,6)]],
}.items():
    ids=trees[page].xpath('//*[@id="content"]//*[@data-id]/@data-id')
    for first,second in pairs:check(first+' picture before caption/dialogue/answer',ids.index(first)<ids.index(second))
for page,tree in trees.items():
    scripts_=tree.xpath('//script[@src]/@src')
    helper=next((i for i,s in enumerate(scripts_) if 'picture-narration.js' in s),None)
    runtime=next((i for i,s in enumerate(scripts_) if 'base.bundle' in s),None)
    check(page+' picture preference initialized before runtime',helper is not None and runtime is not None and helper<runtime)
check('Describe images control enabled',read('assets/config.json')['features']['describeImages'])
check('No picture recordings pending',not set(scope['textIds']+scope['existingIds'])&set(status['pendingTextIds']))
failures=sum(not c['passed'] for c in checks)
report={'scannedSections':103,'imageCount':scope['imageCount'],'meaningfulImages':len(scope['entries']),
        'descriptionCount':len({id for e in scope['entries'] for id in e['descriptionIds']}),
        'installedIds':len(scope['textIds'])+len(scope['existingIds']),
        'newClips':len({v['filename'] for v in read('review/picture-recordings.json').values()}),
        'checks':checks,'failures':failures,'humanListeningReviewComplete':False}
(ROOT/'review/picture-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'{len(checks)-failures}/{len(checks)} picture checks passed; {report["meaningfulImages"]} meaningful images.')
raise SystemExit(bool(failures))
