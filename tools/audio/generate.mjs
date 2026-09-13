#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { execFileSync } from 'node:child_process';
import { speechPlan, timestamps } from './speech-plan.mjs';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const LANG=path.join(ROOT,'content/i18n/en-GB');
const CACHE=path.join(ROOT,'.cache/review-audio');
const {values:args}=parseArgs({options:{
  preview:{type:'boolean'},generate:{type:'boolean'},sync:{type:'boolean'},
  accept:{type:'boolean'},all:{type:'boolean'},id:{type:'string',multiple:true},
  section:{type:'string'},help:{type:'boolean'}
}});
if(args.help){
  console.log('node tools/audio/generate.mjs --preview|--generate [--id TEXT_ID ...|--section SECTION|--all]\nnode tools/audio/generate.mjs --accept --id TEXT_ID  # only after listening\nnode tools/audio/generate.mjs --sync                 # install reviewed clips, update pending report');
  process.exit(0);
}
const manifest=JSON.parse(fs.readFileSync(path.join(ROOT,'review/narration-manifest.json'),'utf8'));
const plans=Object.fromEntries(Object.entries(manifest.entries).map(([id,e])=>[id,speechPlan(id,e,manifest)]));
let selected=Object.keys(plans).filter(id=>args.all||args.id?.includes(id)||manifest.entries[id].sections.includes(args.section));
if(args.id?.some(id=>!plans[id]))throw new Error('One or more requested IDs are absent from the narration manifest');
if((args.preview||args.generate||args.accept)&&!selected.length)throw new Error('Select --all, --section or at least one --id');
if(args.accept&&(!args.id||args.all||args.section))throw new Error('Accept only explicitly named clips after listening: --accept --id TEXT_ID');
fs.mkdirSync(CACHE,{recursive:true});
const metadataPath=plan=>path.join(CACHE,`${plan.id}.${plan.hash}.json`);
const audioPath=plan=>path.join(CACHE,`${plan.id}.${plan.hash}.mp3`);
const readMetadata=plan=>{try{return JSON.parse(fs.readFileSync(metadataPath(plan),'utf8'));}catch{return null;}};
const writeJson=(filename,value)=>{
  const temporary=filename+'.tmp';fs.writeFileSync(temporary,JSON.stringify(value,null,2)+'\n');fs.renameSync(temporary,filename);
};
const audioDuration=filename=>Number(execFileSync('ffprobe',['-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',filename],{encoding:'utf8'}).trim());

if(args.preview){
  for(const id of selected){const p=plans[id];fs.writeFileSync(path.join(CACHE,`${id}.ssml`),p.ssml);}
  writeJson(path.join(CACHE,'preview.json'),selected.map(id=>({id,script:plans[id].spokenText,ratePercent:plans[id].ratePercent,hash:plans[id].hash})));
  if(args.all)writeJson(path.join(ROOT,'review/narration-scripts.json'),Object.fromEntries(selected.map(id=>[id,{script:plans[id].spokenText,ratePercent:plans[id].ratePercent,hash:plans[id].hash}])));
  console.log(`Prepared ${selected.length} SSML previews in ${CACHE}`);
}

function credentials(){
  const env={...process.env};const local=path.join(ROOT,'.env.local');
  if(fs.existsSync(local))for(const line of fs.readFileSync(local,'utf8').split(/\r?\n/)){
    const match=line.match(/^\s*(SPEECH_KEY|SPEECH_REGION)\s*=\s*(.*?)\s*$/);
    if(match&&!env[match[1]])env[match[1]]=match[2].replace(/^(['"])(.*)\1$/,'$2');
  }
  if(!env.SPEECH_KEY||!env.SPEECH_REGION)throw new Error('Audio production needs SPEECH_KEY and SPEECH_REGION in .env.local or the environment. No recordings were generated.');
  return env;
}

if(args.generate){
  const env=credentials();
  const imported=await import('microsoft-cognitiveservices-speech-sdk');
  const sdk=imported.default||imported;
  const config=sdk.SpeechConfig.fromSubscription(env.SPEECH_KEY,env.SPEECH_REGION);
  config.speechSynthesisVoiceName=manifest.voice;
  config.speechSynthesisOutputFormat=sdk.SpeechSynthesisOutputFormat[manifest.audioFormat];
  let generated=0;
  for(const id of selected){
    const plan=plans[id];const existing=readMetadata(plan);
    if(existing?.hash===plan.hash&&fs.existsSync(audioPath(plan)))continue;
    const synth=new sdk.SpeechSynthesizer(config,null);const bookmarks={};const boundaries=[];
    synth.bookmarkReached=(_,event)=>{bookmarks[event.text]=event.audioOffset/10_000_000;};
    synth.wordBoundary=(_,event)=>{boundaries.push({text:event.text,start:event.audioOffset/10_000_000,end:(event.audioOffset+event.duration)/10_000_000});};
    try{
      const result=await new Promise((resolve,reject)=>synth.speakSsmlAsync(plan.ssml,resolve,reject));
      if(result.reason!==sdk.ResultReason.SynthesizingAudioCompleted)throw new Error(`Speech synthesis did not complete for ${id}`);
      const temp=audioPath(plan)+'.tmp.mp3';fs.writeFileSync(temp,Buffer.from(result.audioData));
      const duration=audioDuration(temp);
      if(!(duration>0))throw new Error(`Invalid MP3 duration for ${id}`);
      const timing=timestamps(plan,bookmarks,duration);
      fs.renameSync(temp,audioPath(plan));
      writeJson(metadataPath(plan),{id,hash:plan.hash,voice:manifest.voice,script:plan.spokenText,duration,wordTimestamps:timing,wordBoundaries:boundaries,verifiedByListening:false});
      generated++;console.log(`Generated ${id} (${duration.toFixed(1)} seconds; listening review pending)`);
    }finally{synth.close();}
  }
  console.log(`Generated ${generated} clips; existing matching clips were retained.`);
}

if(args.accept){
  for(const id of selected){
    const plan=plans[id];const data=readMetadata(plan);
    if(!data||!fs.existsSync(audioPath(plan)))throw new Error(`Generate ${id} before accepting it`);
    data.verifiedByListening=true;writeJson(metadataPath(plan),data);
  }
  console.log(`Recorded listening acceptance for ${selected.length} clips.`);
}

if(args.sync){
  const audios=JSON.parse(fs.readFileSync(path.join(LANG,'audios.json'),'utf8'));
  const timings=JSON.parse(fs.readFileSync(path.join(LANG,'timecode/timecode_output.json'),'utf8'));
  const pending=[],ready=[],provisional=[],awaitingReview=[];
  const fallback={};
  for(const scope of ['dash','time','roman','picture','content','vowel']){
    const file=path.join(ROOT,`review/${scope}-recordings.json`);
    if(fs.existsSync(file))Object.assign(fallback,JSON.parse(fs.readFileSync(file,'utf8')));
  }
  for(const [id,plan]of Object.entries(plans)){
    const data=readMetadata(plan);
    if(data?.hash===plan.hash&&data.verifiedByListening&&fs.existsSync(audioPath(plan))){
      const filename=`${id}.review-${plan.hash}.mp3`;
      fs.copyFileSync(audioPath(plan),path.join(LANG,'audio',filename));
      audios[id]=filename;timings[id]={timecodes:[null,{word_timestamps:data.wordTimestamps}]};ready.push(id);
    }else if(fallback[id]?.sourceHash===plan.hash&&fs.existsSync(path.join(LANG,'audio',fallback[id].filename))){
      // Local speech and attributed vowel references have separate technical
      // checks. These do not constitute human listening acceptance.
      audios[id]=fallback[id].filename;
      timings[id]={timecodes:[null,{word_timestamps:fallback[id].wordTimestamps}]};
      provisional.push(id);awaitingReview.push(id);
    }else{
      delete audios[id];delete timings[id];pending.push(id);
      if(data&&fs.existsSync(audioPath(plan)))awaitingReview.push(id);
    }
  }
  writeJson(path.join(LANG,'audios.json'),audios);
  writeJson(path.join(LANG,'timecode/timecode_output.json'),timings);
  writeJson(path.join(LANG,'audio-status.json'),{version:2,voice:manifest.voice,fallbackVoice:'Daniel (en-GB) and attributed IPA reference recordings',pendingTextIds:pending,readyTextIds:ready,provisionalTextIds:provisional,awaitingListeningReview:awaitingReview});
  const mediaPath=path.join(LANG,'media-pending.json');
  const media=JSON.parse(fs.readFileSync(mediaPath,'utf8'));
  media.audioTextIds=pending;
  media.audioListeningReviewTextIds=provisional;
  media.audioPolicy='Local Daniel recordings have scoped speech-recognition checks; practice lists have measured slower pacing and pauses, with isolated-word recognition differences recorded. Isolated vowels use attributed, checksum-verified IPA reference recordings. Human listening review remains pending. Other revised recordings remain unmapped. See audio-status.json and review/CHECKLIST.md.';
  writeJson(mediaPath,media);
  console.log(`Installed ${ready.length} listening-reviewed and ${provisional.length} provisional audio IDs; ${pending.length} await production (${awaitingReview.length} await listening review).`);
  console.log('Run tools/sync_offline_content.py after synchronization.');
}
