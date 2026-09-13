#!/usr/bin/env python3
"""Check activity-letter names in current installed audio, including Easy Read."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
LANG=ROOT/'content/i18n/en-GB'
MODEL_ROOT=ROOT/'.cache/review-audio/recognizer'
os.environ['HF_HOME']=str(MODEL_ROOT)
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--force',action='store_true')
args=parser.parse_args()
read=lambda p:json.loads(p.read_text())
scope=read(ROOT/'review/roman-scope.json')
texts=read(LANG/'texts.json');audios=read(LANG/'audios.json')
report_path=ROOT/'review/letter-installed-audio-audit.json'
previous=read(report_path).get('recordings',{}) if report_path.exists() else {}
entries=[e for e in scope['entries'] if e['kind']=='letter']
jobs={}
for entry in entries:
    for id in entry['variants']:
        marker=re.match(r'^\s*\(([a-z])\)',texts[id])
        if not marker:raise ValueError('Missing activity letter: '+id)
        job=jobs.setdefault(audios[id],{'ids':[],'expectedLetter':marker.group(1),
            'isolated':bool(re.fullmatch(r'\s*\([a-z]\)\s*',texts[id]))})
        if job['expectedLetter']!=marker.group(1):raise ValueError('Conflicting letter mapping: '+id)
        job['ids'].append(id)

aliases={'a':['a','ay'],'b':['b','be','bee'],'c':['c','see','sea'],
    'd':['d','dee'],'e':['e','ee'],'f':['f','eff'],'g':['g','gee'],'h':['h','aitch'],'i':['i','eye']}
carrier=decode_audio(str(ROOT/'.cache/review-audio/roman/letter-context.wav'),sampling_rate=16000)
models={}
def recognize(path,model_name,context):
    if model_name not in models:
        models[model_name]=WhisperModel(model_name,device='cpu',compute_type='int8',
            download_root=str(MODEL_ROOT/'models'),cpu_threads=4,local_files_only=True)
    samples=decode_audio(str(path),sampling_rate=16000)
    if context:samples=np.concatenate([carrier,samples])
    segments,_=models[model_name].transcribe(samples,language='en',word_timestamps=True,
        beam_size=5,vad_filter=not context,condition_on_previous_text=False)
    segments=list(segments);words=[w.word.strip() for s in segments for w in s.words]
    full=' '.join(s.text.strip() for s in segments)
    prefix=[re.sub(r'[^a-z]','',w.lower()) for w in words[:3]]
    context_ok=not context or prefix==['the','letter','is']
    transcript=' '.join(words[3:] if context else words)
    tokens=re.findall(r'[a-z]+',transcript.lower())
    return {'model':model_name,'text':transcript,'fullRecognition':full,
        'opening':tokens[0] if tokens else '',
        'noRomanNumeralAnnouncement':not bool(re.search(r'\broman\b|\bnumeral\b',full,re.I)),
        'contextVerified':context_ok,
        'recognitionContext':'Neutral spoken carrier: The letter is. No expected letter supplied; carrier excluded from production audio.' if context else None}

records={}
def save():
    failures=[f for f,r in records.items() if not r['passed']]
    report={'checkedAt':datetime.now(timezone.utc).isoformat(),'source':'Current installed MP3s selected by audios.json',
        'scannedSections':scope['scannedSections'],'activityLabels':len(entries),
        'audioIds':sum(len(j['ids']) for j in jobs.values()),'expectedRecordings':len(jobs),
        'checkedRecordings':len(records),'failures':failures,'complete':len(records)==len(jobs) and not failures,
        'humanListeningReviewComplete':False,'recordings':records}
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

for index,(filename,job) in enumerate(jobs.items(),1):
    path=LANG/'audio'/filename;digest=hashlib.sha256(path.read_bytes()).hexdigest()
    old=previous.get(filename,{})
    if not args.force and old.get('sha256')==digest and old.get('expectedLetter')==job['expectedLetter'] and old.get('passed'):
        records[filename]={**old,**job}
    else:
        attempts=[];passed=False
        contexts=[True] if job['isolated'] else [False,True]
        for context in contexts:
            for model in ['base.en','tiny.en']:
                result=recognize(path,model,context);attempts.append(result)
                passed=result['contextVerified'] and result['noRomanNumeralAnnouncement'] and result['opening'] in aliases[job['expectedLetter']]
                if passed:break
            if passed:break
        records[filename]={**job,'sha256':digest,'recognitionAttempts':attempts,'passed':passed}
    save()
    if index%10==0 or not records[filename]['passed'] or index==len(jobs):
        print(f'{index}/{len(jobs)} letter clips checked; {sum(not r["passed"] for r in records.values())} failures',flush=True)
raise SystemExit(any(not r['passed'] for r in records.values()))
