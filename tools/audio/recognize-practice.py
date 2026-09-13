#!/usr/bin/env python3
"""Recognize isolated practice words with a neutral carrier, retaining both model outputs."""
import argparse
import json
import os
import re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/'.cache/review-audio/content'
MODEL_ROOT=ROOT/'.cache/review-audio/recognizer'
os.environ['HF_HOME']=str(MODEL_ROOT)
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
parser=argparse.ArgumentParser();parser.add_argument('--hash',action='append',required=True);args=parser.parse_args()
models={name:WhisperModel(name,device='cpu',compute_type='int8',download_root=str(MODEL_ROOT/'models'),cpu_threads=4) for name in ['base.en','tiny.en']}
carrier=decode_audio(str(CACHE/'word-context.wav'),sampling_rate=16000)
offset=len(carrier)/16000
normal=lambda s:re.sub(r'[^a-z]','',s.lower())
for job in json.loads((CACHE/'jobs.json').read_text()):
 if job['hash'] not in args.hash:continue
 file=CACHE/(job['hash']+'.json');data=json.loads(file.read_text())
 samples=decode_audio(str(CACHE/(job['hash']+'.mp3')),sampling_rate=16000)
 expected=[word.strip(' .:') for word in job['script'].split(',')]
 levels=np.array([np.sqrt(np.mean(samples[i:i+160]**2)) for i in range(0,len(samples),160)])
 frames=np.flatnonzero(levels>max(float(levels.max())*.025,.0004))
 cuts=np.flatnonzero(np.diff(frames)>30)+1
 islands=np.split(frames,cuts)
 bounds=[(max(0,(int(part[0])-7)*.01),min(len(samples)/16000,(int(part[-1])+8)*.01)) for part in islands]
 if len(bounds)!=len(expected):raise ValueError(f'Expected {len(expected)} spoken words; found {len(bounds)} in {job["hash"]}')
 output=[];evidence=[]
 for word,(start,end) in zip(expected,bounds):
  candidates=[]
  audio=np.concatenate([carrier,samples[int(start*16000):int(end*16000)],np.zeros(3200,dtype=np.float32)])
  for name,model in models.items():
   segments,_=model.transcribe(audio,language='en',word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False)
   words=[w for s in segments for w in s.words]
   if [normal(w.word) for w in words[:3]]!=['the','word','is']:continue
   words=words[3:]
   text=' '.join(w.word.strip() for w in words)
   candidates.append({'model':name,'text':text,'words':[{'word':w.word,'start':max(start,start+w.start-offset),'end':min(end,start+w.end-offset),'probability':w.probability} for w in words]})
  if not candidates:raise ValueError('Neutral context not recognized')
  chosen=next((c for c in candidates if normal(c['text'])==normal(word)),candidates[0])
  output.extend(chosen['words']);evidence.append({'sourceInterval':[start,end],'candidates':candidates,'selectedModel':chosen['model']})
  print(word, '=>', chosen['text'],flush=True)
 record={'model':'base.en/tiny.en+isolated-word-context','text':' '.join(w['word'].strip() for w in output),'words':output,'recognitionContext':'Each unchanged spoken word isolated at teaching pauses and preceded by The word is. No expected word or spelling supplied to either recognizer.','segments':evidence}
 data.setdefault('recognitions',{})[record['model']]=record
 file.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
