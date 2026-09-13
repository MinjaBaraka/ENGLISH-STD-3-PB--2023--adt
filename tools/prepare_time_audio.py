#!/usr/bin/env python3
"""Restore the Shabani timetable narration and audit clock speech across the spine."""
import json,re
from pathlib import Path
from lxml import html
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
def write(p,v):(ROOT/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
texts=read('content/i18n/en-GB/texts.json');changes=read('review/content-changes.json')
# The image and the row transcripts formerly described the same ten rows.
# Keep the image, announce it briefly, and read each accessible row once.
p=ROOT/'pg041_sec001.html';tree=html.fromstring(p.read_text())
description='Shabani’s daily routine, continued.'
tree.xpath('//*[@data-id="pg041_im003"]')[0].set('alt',description)
for id in ['pg041_im003','pg041_im003_easy_read']:
    texts[id]=description
    if id not in changes['changedTextIds']:changes['changedTextIds'].append(id)
rows=tree.xpath('//*[@data-id="pg041_n0002"]')[0].getparent()
rows.set('class','review-audio-only')
p.write_text('<!DOCTYPE html>\n'+html.tostring(tree,encoding='unicode',method='html')+'\n')

dash=set(read('review/dash-scope.json')['textIds'])
scope=set();clocks=[];sections=set()
pages=read('content/pages.json')
for page in pages:
    tree=html.fromstring((ROOT/page['href']).read_text())
    for base in tree.xpath('//*[@id="content"]//*[@data-id]/@data-id'):
        variants=[id for id in [base,base+'_easy_read'] if id in texts]
        if re.search(r'\b\d{1,2}:\d{2}\s*[ap]m\b',texts[base],re.I):
            clocks.append({'section':page['section_id'],'textId':base,'variants':variants})
            scope.update(variants);sections.add(page['section_id'])
        if page['section_id'] in ['pg040_sec002','pg041_sec001']:
            scope.update(variants);sections.add(page['section_id'])
write('review/time-scope.json',{'version':1,'voice':'Daniel','language':'en-GB','scannedSections':len(pages),'sections':sorted(sections),'textIds':sorted(scope-dash),'existingDashIds':sorted(scope&dash),'clockEntries':clocks,'tableRows':{'pg040_sec002':7,'pg041_sec001':10}})
write('content/i18n/en-GB/texts.json',texts);write('review/content-changes.json',changes)
print(f'{len(scope-dash)} time-batch IDs; {len(scope&dash)} already recorded; {len(clocks)} clock entries across {len(sections)} sections.')
