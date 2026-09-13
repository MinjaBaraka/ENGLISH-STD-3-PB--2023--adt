#!/usr/bin/env python3
"""Listen computationally to generated MP3s locally; never mark human listening complete."""
from pathlib import Path
import os,json,argparse
ROOT=Path(__file__).resolve().parents[2]
MODEL_ROOT=ROOT/'.cache/review-audio/recognizer'
os.environ['HF_HOME']=str(MODEL_ROOT)
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel
parser=argparse.ArgumentParser();parser.add_argument('--scope',choices=['dash','time','roman','picture','content'],default='dash');parser.add_argument('--model',default='base.en');parser.add_argument('--hash',action='append');parser.add_argument('--force',action='store_true');args=parser.parse_args()
CACHE=ROOT/'.cache/review-audio'/args.scope
model=WhisperModel(args.model,device='cpu',compute_type='int8',download_root=str(MODEL_ROOT/'models'),cpu_threads=4)
for job in json.loads((CACHE/'jobs.json').read_text()):
    if args.hash and job['hash'] not in args.hash:continue
    path=CACHE/(job['hash']+'.json')
    if not path.is_file():continue
    data=json.loads(path.read_text())
    if data.get('recognition',{}).get('model')==args.model and not args.force:continue
    segments,info=model.transcribe(str(CACHE/(job['hash']+'.mp3')),language='en',word_timestamps=True,beam_size=5,vad_filter=True,vad_parameters={'min_silence_duration_ms':300},condition_on_previous_text=False)
    segments=list(segments)
    data['recognition']={'model':args.model,'text':' '.join(s.text.strip() for s in segments),'words':[{'word':w.word,'start':w.start,'end':w.end,'probability':w.probability} for s in segments for w in s.words]}
    data.setdefault('recognitions',{})[args.model]=data['recognition']
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(job['hash'],data['recognition']['text'],flush=True)
