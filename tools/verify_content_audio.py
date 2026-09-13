#!/usr/bin/env python3
"""Check the installed page 49 column cues and page 52 revised introduction."""
import hashlib
import json
from pathlib import Path
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
def read(path): return json.loads((ROOT / path).read_text())
scope = read('review/content-scope.json')
records = read('review/content-recordings.json')
audios = read('content/i18n/en-GB/audios.json')
texts = read('content/i18n/en-GB/texts.json')
scripts = read('review/narration-scripts.json')
timings = read('content/i18n/en-GB/timecode/timecode_output.json')
status = read('content/i18n/en-GB/audio-status.json')
checks = []
def check(name, passed):
    checks.append({'check': name, 'passed': bool(passed)})
    if not passed: print('FAIL:', name)

clips = {}
for id in scope['textIds']:
    record = records[id]
    path = ROOT / 'content/i18n/en-GB/audio' / record['filename']
    check(id + ' installed current recording', audios.get(id) == record['filename'] and record['sourceHash'] == scripts[id]['hash'] and id not in status['pendingTextIds'])
    if record.get('practicePacingVerified'):
        check(id + ' slower practice pacing', record['wordsPerMinute'] == 116 and record['wordPauseMs'] == 600 and record['minimumMeasuredPause'] >= .4 and record['contentVerified'] is False)
    else:
        check(id + ' recognized requested speech', record['contentVerified'] and record['requiredPhrasesVerified'] == scope['requiredPhrases'].get(id, []))
    check(id + ' mapped recognized word timing', timings[id]['timecodes'][1]['word_timestamps'] == record['wordTimestamps'])
    check(id + ' valid timing intervals', all(0 <= word['start'] <= word['end'] <= record['duration'] for word in record['wordTimestamps']))
    check(id + ' honest listening status', record['listeningReviewed'] is False)
    check(id + ' nonempty audio exists', path.is_file() and path.stat().st_size > 1000)
    if path.is_file(): clips[record['filename']] = hashlib.sha256(path.read_bytes()).hexdigest()

columns = [
    ['pg049_sec001_table1_column1', *[f'pg049_n{i:04d}' for i in range(7, 13)]],
    ['pg049_sec001_table1_column2', *[f'pg049_n{i:04d}' for i in range(14, 17)]],
    ['pg049_sec001_table1_column3', *[f'pg049_n{i:04d}' for i in range(18, 23)]],
]
expected = ['pg049_n0002', 'pg049_n0003', *sum(columns, []), 'pg049_sec001_answer_dash_01']
for section in scope['sections']:
    tree = html.fromstring((ROOT / (section + '.html')).read_text())
    ids = tree.xpath('//*[@id="content"]//*[@data-id]/@data-id')
    if section == 'pg049_sec001':
        check('pg049 each column cue precedes all its words', ids == expected)
        for column in columns:
            cue = tree.xpath('//*[@data-id=$id]', id=column[0])[0]
            check(column[0] + ' is audio-only', 'review-audio-only' in cue.get('class', ''))
        check('Pronoun I stays unchanged', texts['pg049_n0007'] == 'I')
        check('Answer textarea retained', len(tree.xpath('//textarea')) == 1)
    elif section == 'pg052_sec001':
        paragraph = 'Conjunctions are words used to join words or sentences together. In this unit, you will learn how to connect ideas using the words and and but. You will use the conjunction and to connect simple sentences of the same status. You will also use the conjunction but to connect contrasting ideas. The competencies developed will enable you to use them in various communicative situations orally/using sign language and in writing.'
        check('pg052 exact requested paragraph in translation and HTML', texts['pg052_n0023'] == paragraph and tree.xpath('//*[@data-id="pg052_n0023"]')[0].text_content() == paragraph)
        check('pg052 Easy Read includes using sign language', 'using sign language' in texts['pg052_n0023_easy_read'])
    for suffix in ['', '_easy_read']:
        check(section + suffix + ' complete playback sequence', all(id + suffix in audios and (ROOT / 'content/i18n/en-GB/audio' / audios[id + suffix]).is_file() for id in ids))

failures = sum(not check['passed'] for check in checks)
report = {'sections': scope['sections'], 'audioIds': len(records), 'distinctClips': len(clips), 'installedSha256': clips, 'checks': checks, 'failures': failures, 'humanListeningReviewComplete': False}
(ROOT / 'review/content-verification.json').write_text(json.dumps(report, indent=2) + '\n')
print(f'{len(checks)-failures}/{len(checks)} content checks passed; {len(clips)} clips serving {len(records)} IDs.')
raise SystemExit(bool(failures))
