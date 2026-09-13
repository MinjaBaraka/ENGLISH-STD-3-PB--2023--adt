#!/usr/bin/env python3
"""Disambiguate isolated letters using a neutral spoken carrier, not an expected-letter prompt.

The carrier says only 'The letter is'. It is never packaged. Recognition timings
are shifted back onto the unchanged production MP3 and both transcripts retained.
"""
import json, os, argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/'.cache/review-audio/roman'
MODEL_ROOT=ROOT/'.cache/review-audio/recognizer'
os.environ['HF_HOME']=str(MODEL_ROOT)
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
parser=argparse.ArgumentParser();parser.add_argument('--model',default='base.en');parser.add_argument('--hash',action='append');parser.add_argument('--force',action='store_true');args=parser.parse_args()
manifest=json.loads((ROOT/'review/narration-manifest.json').read_text())['entries']
model=WhisperModel(args.model,device='cpu',compute_type='int8',download_root=str(MODEL_ROOT/'models'),cpu_threads=4)
carrier=decode_audio(str(CACHE/'letter-context.wav'),sampling_rate=16000)
offset=len(carrier)/16000
key=args.model+'+letter-context'
for job in json.loads((CACHE/'jobs.json').read_text()):
    if args.hash and job['hash'] not in args.hash:continue
    if not all(manifest[id]['profile'].get('label')=='letter' for id in job['ids']):continue
    path=CACHE/(job['hash']+'.json')
    if not path.exists():continue
    data=json.loads(path.read_text())
    if key in data.get('recognitions',{}) and not args.force:continue
    samples=np.concatenate([carrier,decode_audio(str(CACHE/(job['hash']+'.mp3')),sampling_rate=16000)])
    segments,_=model.transcribe(samples,language='en',word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False)
    segments=list(segments)
    all_words=[w for s in segments for w in s.words]
    prefix=[w.word.strip(' .,!?;:').lower() for w in all_words[:3]]
    if prefix!=['the','letter','is']:raise ValueError('Neutral carrier was not recognized: '+str(prefix))
    recognized=[{'word':w.word,'start':max(0,w.start-offset),'end':max(0,min(data['duration'],w.end-offset)),'probability':w.probability}
                for w in all_words[3:]]
    record={'model':key,'text':' '.join(w['word'].strip() for w in recognized),'words':recognized,
            'recognitionContext':'Neutral spoken carrier: The letter is. No expected letter supplied. Carrier excluded from production audio.',
            'fullRecognition':' '.join(s.text.strip() for s in segments),'offsetSeconds':offset}
    data.setdefault('recognitions',{})[key]=record
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(job['hash'],record['text'],flush=True)
