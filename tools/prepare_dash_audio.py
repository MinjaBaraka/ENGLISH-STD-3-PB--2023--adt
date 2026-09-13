#!/usr/bin/env python3
"""Audit the complete reading spine and wire every visible answer space to speech."""
from pathlib import Path
import json
import re
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
LANG=ROOT/'content/i18n/en-GB'
texts=json.loads((LANG/'texts.json').read_text())
changes=json.loads((ROOT/'review/content-changes.json').read_text())
pages=json.loads((ROOT/'content/pages.json').read_text())
pattern=re.compile(r'\[\[blank:[^\]]+\]\]|_{2,}')
rows=[];scope=set();added=[];excluded=[]
for page in pages:
    path=ROOT/page['href'];tree=html.fromstring(path.read_text());modified=False
    section=page['section_id']
    fields=tree.xpath('//*[@id="content"]//textarea|//*[@id="content"]//input[not(@type) or @type="text"]')
    for index,field in enumerate(fields,1):
        # These six legacy fields are explicitly hidden by the authored page.
        # The oral exercise has no visible answer spaces to announce.
        if section=='pg015_sec001' or field.get('hidden') is not None or field.get('type')=='hidden':
            excluded.append({'section':section,'field':field.get('data-aria-id'),'reason':'hidden response control'})
            continue
        previous=field.getprevious()
        if previous is not None and texts.get(previous.get('data-id'))=='dash':
            cue=previous.get('data-id')
        else:
            cue=f'{section}_answer_dash_{index:02d}'
            node=html.Element('span',{'data-id':cue,'class':'review-audio-only'})
            node.text='dash';field.addprevious(node);modified=True
            for id in [cue,cue+'_easy_read']:
                texts[id]='dash'
                if id not in changes['changedTextIds']:changes['changedTextIds'].append(id)
            added.append(cue)
        scope.update([cue,cue+'_easy_read'])
        rows.append({'section':section,'kind':'response field','textId':cue,'fieldId':field.get('data-aria-id'),'count':1})
    for element in tree.xpath('//*[@id="content"]//*[@data-id]'):
        id=element.get('data-id');matches=pattern.findall(texts.get(id,''))
        if not matches:continue
        scope.add(id)
        if id+'_easy_read' in texts:scope.add(id+'_easy_read')
        rows.append({'section':section,'kind':'sentence blank','textId':id,'count':len(matches)})
    if modified:
        path.write_text('<!DOCTYPE html>\n'+html.tostring(tree,encoding='unicode',method='html')+'\n')

# The repaired page 49 passage uses separate translated prefixes and suffixes.
# Record those with the dash cues so the complete passage works immediately.
for n in range(29,36):
    for suffix in ['', '_suffix']:
        for mode in ['', '_easy_read']:
            id=f'pg049_n{n:04d}'+suffix+mode
            if id in texts:scope.add(id)

report={'version':1,'provider':'macos','voice':'Daniel','language':'en-GB',
        'scannedSections':len(pages),'affectedSections':sorted({r['section'] for r in rows}),
        'blankCount':sum(r['count'] for r in rows),'occurrences':rows,
        'excludedControls':excluded,'textIds':sorted(scope)}
(ROOT/'review/dash-scope.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
(LANG/'texts.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2)+'\n')
(ROOT/'review/content-changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
print(f"Scanned {len(pages)} sections: {report['blankCount']} answer spaces in {len(report['affectedSections'])} sections; {len(added)} missing cues added; {len(scope)} audio IDs.")
