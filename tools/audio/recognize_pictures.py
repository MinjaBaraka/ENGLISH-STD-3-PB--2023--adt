#!/usr/bin/env python3
"""Recognize short descriptions with neutral audio context, without text prompts.

The unchanged production clip follows 'Look at the picture.' The carrier is
never installed; timestamps are shifted back and both transcripts retained.
"""
import argparse, json, os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/'.cache/review-audio/picture'
MODEL_ROOT=ROOT/'.cache/review-audio/recognizer'
os.environ['HF_HOME']=str(MODEL_ROOT)
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
parser=argparse.ArgumentParser()
parser.add_argument('--model',default='base.en')
parser.add_argument('--hash',action='append')
parser.add_argument('--force',action='store_true')
args=parser.parse_args()
model=WhisperModel(args.model,device='cpu',compute_type='int8',download_root=str(MODEL_ROOT/'models'),cpu_threads=4)
carrier=decode_audio(str(CACHE/'picture-context.wav'),sampling_rate=16000)
offset=len(carrier)/16000
key=args.model+'+picture-context'
for job in json.loads((CACHE/'jobs.json').read_text()):
    if args.hash and job['hash'] not in args.hash:continue
    path=CACHE/(job['hash']+'.json')
    if not path.exists():continue
    data=json.loads(path.read_text())
    if key in data.get('recognitions',{}) and not args.force:continue
    samples=np.concatenate([carrier,decode_audio(str(CACHE/(job['hash']+'.mp3')),sampling_rate=16000)])
    segments,_=model.transcribe(samples,language='en',word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False)
    segments=list(segments)
    all_words=[w for s in segments for w in s.words]
    prefix=[w.word.strip(' .,!?;:').lower() for w in all_words[:4]]
    if prefix!=['look','at','the','picture']:raise ValueError('Neutral carrier was not recognized: '+str(prefix))
    recognized=[{'word':w.word,'start':max(0,w.start-offset),'end':max(0,min(data['duration'],w.end-offset)),'probability':w.probability} for w in all_words[4:]]
    record={'model':key,'text':' '.join(w['word'].strip() for w in recognized),'words':recognized,
        'recognitionContext':'Neutral spoken carrier: Look at the picture. No expected description supplied. Carrier excluded from production audio.',
        'fullRecognition':' '.join(s.text.strip() for s in segments),'offsetSeconds':offset}
    data.setdefault('recognitions',{})[key]=record
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(job['hash'],record['text'],flush=True)
