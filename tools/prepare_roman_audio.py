#!/usr/bin/env python3
"""Audit numbering across the full spine and select real replacement recordings."""
import json
import re
from pathlib import Path
from lxml import html
from build_narration_manifest import build

ROOT = Path(__file__).resolve().parents[1]
def read(p): return json.loads((ROOT / p).read_text())
texts = read('content/i18n/en-GB/texts.json')
manifest = build()['entries']
pages = read('content/pages.json')
changes = read('review/content-changes.json')
restored_labels = []
for id,entry in manifest.items():
    if id.endswith('_easy_read') or entry['profile'].get('label')!='letter':continue
    easy_id=id+'_easy_read'
    if easy_id not in texts:continue
    marker=re.match(r'^\s*(\([a-z]\))',texts[id])
    if marker and not re.match(r'^\s*\([a-z]\)',texts[easy_id]):
        # Simplifying instructions must retain their activity identity.
        texts[easy_id]=marker.group(1)+' '+texts[easy_id].lstrip()
        restored_labels.append(easy_id)
        if easy_id not in changes['changedTextIds']:changes['changedTextIds'].append(easy_id)
if restored_labels:
    (ROOT/'content/i18n/en-GB/texts.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'review/content-changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
    manifest=build()['entries']
installed = {}
for scope in ['dash', 'time']:
    installed.update(read(f'review/{scope}-recordings.json'))
audios = read('content/i18n/en-GB/audios.json')
entries = []
selected = set()
for page in pages:
    tree = html.fromstring((ROOT / page['href']).read_text())
    for base in tree.xpath('//*[@id="content"]//*[@data-id]/@data-id'):
        profile = manifest.get(base, {}).get('profile', {})
        if not (profile.get('label') or profile.get('romanStandards')):
            continue
        variants = [id for id in [base, base + '_easy_read'] if id in texts]
        entries.append({'section': page['section_id'], 'textId': base,
                        'kind': profile.get('label', 'standard-reference'),
                        'printedText': texts[base], 'variants': variants})
        selected.update(variants)
existing = {id for id in selected if id in installed and audios.get(id) == installed[id]['filename']
            and (manifest[id]['profile'].get('label') != 'roman'
                 or installed[id]['wordTimestamps'][0]['end'] > installed[id]['wordTimestamps'][0]['start'])}
result = {'version': 1, 'voice': 'Daniel', 'language': 'en-GB',
          'scannedSections': len(pages), 'sections': sorted({e['section'] for e in entries}),
          'textIds': sorted(selected - existing), 'existingIds': sorted(existing),
          'entries': entries,
          'contextDecisions': {'pg041_n0013': 'Activity letter i follows h on page 40; say the letter name.',
                               'pg006_n0004': 'Standards III–VI means Standards three to six.',
                               'pg006_n0005': 'Standard III means Standard three.'}}
(ROOT / 'review/roman-scope.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(f'{len(entries)} numbered/lettered entries across {len(result["sections"])} sections; '
      f'{len(selected-existing)} IDs to record; {len(existing)} existing recordings retained; '
      f'{len(restored_labels)} Easy Read activity labels restored.')
