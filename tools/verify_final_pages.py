#!/usr/bin/env python3
"""Verify the eleven requested corrections on pages 62–72."""
import hashlib
import json
from pathlib import Path
from lxml import html
ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads((ROOT/path).read_text())
texts=read('content/i18n/en-GB/texts.json');audios=read('content/i18n/en-GB/audios.json')
scripts=read('review/narration-scripts.json');roman=read('review/roman-recordings.json')
content=read('review/content-recordings.json');vowels=read('review/vowel-recordings.json')
sections=['pg062_sec002','pg064_sec001','pg065_sec001','pg066_sec002','pg067_sec001','pg068_sec001','pg069_sec003','pg070_sec002','pg072_sec001']
trees={section:html.fromstring((ROOT/(section+'.html')).read_text()) for section in sections}
checks=[]
def check(name,passed):
 checks.append({'check':name,'passed':bool(passed)})
 if not passed:print('FAIL:',name)
def installed(id,record):
 return audios.get(id)==record.get('filename') and record.get('sourceHash')==scripts[id]['hash'] and (ROOT/'content/i18n/en-GB/audio'/record['filename']).is_file()

requested='(a) Read aloud/sign the following story and answer the questions that follow orally or using sign language.'
check('pg062 exact requested instruction',texts['pg062_n0049']==requested and trees['pg062_sec002'].xpath('//*[@data-id="pg062_n0049"]')[0].text_content()==requested)
for suffix in ['', '_easy_read']:
 id='pg062_n0049'+suffix
 check(id+' instruction narration available',installed(id,roman[id]) and 'or using sign language' in roman[id]['script'])

for section in ['pg064_sec001','pg068_sec001','pg069_sec003','pg070_sec002']:
 for id in trees[section].xpath('//*[@id="content"]//*[@data-id]/@data-id'):
  if not texts[id].startswith('('):continue
  for suffix in ['', '_easy_read']:
   key=id+suffix;record=roman[key]
   check(key+' checked number or activity letter',installed(key,record) and record['labelsVerified'] and 'roman' not in record['recognizedText'].lower() and 'numeral' not in record['recognizedText'].lower())
for id,letter in [('pg069_n0038','c'),('pg070_n0030','d')]:
 for suffix in ['', '_easy_read']:check(id+suffix+' says letter '+letter,roman[id+suffix]['label']['kind']=='letter' and roman[id+suffix]['label']['expected']==letter)

speakers=trees['pg065_sec001'].xpath('//*[contains(concat(" ",@class," ")," review-speaker ")]')
check('pg065 seven separate coloured speaker labels',len(speakers)==7)
for speaker in speakers:
 id=speaker.get('data-id');check(id+' speaker text separate',texts[id] in ['Tutu:','Monde:','Mother:'])
for element in trees['pg065_sec001'].xpath('//*[@id="content"]//*[@data-id]'):
 id=element.get('data-id')
 if not id.endswith('_speaker'):check(id+' no repeated or coloured speaker in dialogue words',not texts[id+'_easy_read'].startswith(('Tutu:','Monde:','Mother:')) and 'review-speaker' not in element.get('class',''))
 for suffix in ['', '_easy_read']:check(id+suffix+' complete dialogue recording',installed(id+suffix,content[id+suffix]))

check('Twelve distinct isolated vowel MP3s',len(vowels)==24 and len({r['filename'] for r in vowels.values()})==12)
for id,record in vowels.items():
 check(id+' recorded phoneme matches displayed heading',texts[id]=='/'+record['script']+'/' and installed(id,record))
 check(id+' source-labelled sound, not letter-name TTS',record['provider']=='ipa-reference' and record['sourceVerified'] and record['source']['recordedPhoneme']==record['recordedPhoneme'])
 path=ROOT/'content/i18n/en-GB/audio'/record['filename']
 check(id+' checked installed audio bytes',hashlib.sha256(path.read_bytes()).hexdigest()==record['installedSha256'])
 check(id+' displayed vowel has an audible highlight interval',len(record['wordTimestamps'])==1 and 0<record['wordTimestamps'][0]['start']<record['wordTimestamps'][0]['end']<record['duration'])
 check(id+' human listening not falsely certified',record['listeningReviewed'] is False)
check('Vowel attribution packaged with the audio',(ROOT/'content/i18n/en-GB/audio/VOWEL-ATTRIBUTION.md').is_file())
table=trees['pg067_sec001'].xpath('//table[.//*[@data-id="pg067_n0041"]]')[0]
check('pg067 long-vowel headers remain visible on mobile','max-sm:hidden' not in table.get('class',''))

for id in ['pg068_n0005','pg068_n0032']:
 for suffix in ['', '_easy_read']:
  record=content[id+suffix]
  check(id+suffix+' recorded at slower teaching pace',installed(id+suffix,record) and record['wordsPerMinute']==116 and record['practicePacingVerified'])
  check(id+suffix+' thirty practice words retain deliberate gaps',len(record['wordTimestamps'])==15 and record['wordPauseMs']==600 and record['minimumMeasuredPause']>=.4)
lines=trees['pg068_sec001'].xpath('//*[contains(concat(" ",@class," ")," review-sentence-line ")]')
check('pg068 four separate closing sentence elements',len(lines)==4 and len({e.get('data-id') for e in lines})==4)
check('Closing sentence styles apply to owners, not highlighted words','#content .review-sentence-line { display: block;' in (ROOT/'assets/review-fixes.css').read_text())
for suffix in ['', '_easy_read']:
 id='pg072_n0002'+suffix
 check(id+' requested heading and audio',texts[id]=='Activity 5: Oral/signing practice' and installed(id,content[id]))

failures=sum(not c['passed'] for c in checks)
(ROOT/'review/final-pages-verification.json').write_text(json.dumps({'sections':sections,'sourceRequests':11,'checks':checks,'failures':failures,'humanListeningReviewComplete':False},indent=2)+'\n')
print(f'{len(checks)-failures}/{len(checks)} final-page checks passed across all 11 requests.')
raise SystemExit(bool(failures))
