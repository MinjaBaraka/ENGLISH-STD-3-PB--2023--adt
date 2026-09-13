#!/usr/bin/env python3
"""Independently transcribe the installed MP3s for every answer blank.

Read current audios.json paths rather than the production cache. No expected
transcript is supplied to recognition. This is not a human listening review.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
LANG=ROOT/'content/i18n/en-GB'
MODEL_ROOT=ROOT/'.cache/review-audio/recognizer'
os.environ['HF_HOME']=str(MODEL_ROOT)
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--force',action='store_true')
args=parser.parse_args()
scope=json.loads((ROOT/'review/dash-scope.json').read_text())
audios=json.loads((LANG/'audios.json').read_text())
report_path=ROOT/'review/dash-installed-audio-audit.json'
previous=json.loads(report_path.read_text()).get('recordings',{}) if report_path.exists() else {}
jobs={}
for occurrence in scope['occurrences']:
    for id in [occurrence['textId'],occurrence['textId']+'_easy_read']:
        filename=audios[id]
        job=jobs.setdefault(filename,{'ids':[],'expectedDashCount':occurrence['count']})
        if job['expectedDashCount']!=occurrence['count']:
            raise ValueError('Conflicting blank counts for '+filename)
        job['ids'].append(id)

models={}
def recognize(path,model_name):
    if model_name not in models:
        models[model_name]=WhisperModel(model_name,device='cpu',compute_type='int8',
            download_root=str(MODEL_ROOT/'models'),cpu_threads=4,local_files_only=True)
    segments,_=models[model_name].transcribe(str(path),language='en',word_timestamps=True,
        beam_size=5,vad_filter=True,vad_parameters={'min_silence_duration_ms':300},condition_on_previous_text=False)
    segments=list(segments)
    words=[{'word':w.word,'start':w.start,'end':w.end} for s in segments for w in s.words]
    text=' '.join(s.text.strip() for s in segments)
    dash_words=[w for w in words if re.search(r'\bdash\b',w['word'],re.I) or re.fullmatch(r'\s*[-–—_]+\s*',w['word'])]
    return {'model':model_name,'text':text,'dashCount':len(dash_words),'dashIntervals':dash_words}

records={}
def save():
    failures=[name for name,r in records.items() if not r['passed']]
    result={'checkedAt':datetime.now(timezone.utc).isoformat(),'source':'Installed MP3 files selected by current audios.json',
        'scannedSections':scope['scannedSections'],'blankCount':scope['blankCount'],
        'expectedRecordings':len(jobs),'checkedRecordings':len(records),
        'audioIds':sum(len(j['ids']) for j in jobs.values()),'failures':failures,
        'complete':len(records)==len(jobs) and not failures,'humanListeningReviewComplete':False,'recordings':records}
    report_path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')

for index,(filename,job) in enumerate(jobs.items(),1):
    path=LANG/'audio'/filename
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    cached=previous.get(filename,{})
    if not args.force and cached.get('sha256')==digest and cached.get('expectedDashCount')==job['expectedDashCount'] and cached.get('passed'):
        records[filename]={**cached,**job}
    else:
        attempts=[]
        for model_name in ['base.en','tiny.en']:
            result=recognize(path,model_name);attempts.append(result)
            if result['dashCount']==job['expectedDashCount']:break
        records[filename]={**job,'sha256':digest,'recognitionAttempts':attempts,
            'passed':attempts[-1]['dashCount']==job['expectedDashCount']}
    save()
    if index%10==0 or not records[filename]['passed'] or index==len(jobs):
        print(f'{index}/{len(jobs)} installed clips checked; {sum(not r["passed"] for r in records.values())} failures',flush=True)
raise SystemExit(any(not r['passed'] for r in records.values()))
