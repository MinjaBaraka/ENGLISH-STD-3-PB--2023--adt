#!/usr/bin/env node
// Local British English production for a reviewed correction scope.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {parseArgs} from 'node:util';
import {speechPlan} from './speech-plan.mjs';
import {alignRecognizedWords} from './dash-alignment.mjs';
import {danielScript} from './daniel-script.mjs';
import {verifyClockSpeech} from './clock-verification.mjs';
import {verifyLabelSpeech} from './label-verification.mjs';
import {verifyPictureSpeech} from './picture-verification.mjs';
import {verifyContentSpeech} from './content-verification.mjs';
import {verifyPracticePacing} from './practice-pacing.mjs';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const LANG=path.join(ROOT,'content/i18n/en-GB');
const {values:args}=parseArgs({options:{scope:{type:'string',default:'dash'},generate:{type:'boolean'},install:{type:'boolean'},id:{type:'string',multiple:true}}});
const scopeName=args.scope;
if(!['dash','time','roman','picture','content'].includes(scopeName))throw new Error('Choose --scope dash, time, roman, picture or content');
const CACHE=path.join(ROOT,'.cache/review-audio',scopeName);
const read=file=>JSON.parse(fs.readFileSync(file,'utf8'));
const write=(file,value)=>fs.writeFileSync(file,JSON.stringify(value,null,2)+'\n');
fs.mkdirSync(CACHE,{recursive:true});
const manifest=read(path.join(ROOT,'review/narration-manifest.json'));
const scope=read(path.join(ROOT,`review/${scopeName}-scope.json`));
const plans={};const jobs={};
for(const id of scope.textIds){
  const entry=manifest.entries[id];
  if(!entry)throw new Error(`Rebuild the narration manifest: missing ${id}`);
  const plan=speechPlan(id,entry,manifest);
  if(entry.profile?.phoneme)throw new Error('Isolated phonemes need the dedicated vowel recording workflow; never send IPA letters to ordinary text-to-speech.');
  let nativeScript=danielScript(plan.spokenText,scopeName!=='dash'?plan.groups:undefined,['roman','content'].includes(scopeName)?entry.profile:{});
  for(const [word,milliseconds] of Object.entries(scope.nativePauseAfterWords?.[id]||{})){
    if(!/^[A-Za-z]+$/.test(word)||!Number.isInteger(milliseconds)||milliseconds<0||milliseconds>2000)throw new Error('Invalid native word pause');
    nativeScript=nativeScript.replace(new RegExp(`\\b${word}\\b`,'g'),`${word} [[slnc ${milliseconds}]]`);
  }
  const hash=createHash('sha256').update(JSON.stringify(scopeName==='dash'?{script:plan.spokenText,voice:'Daniel',wpm:145,dashPauseMs:[200,300],version:2}:{nativeScript,voice:'Daniel',wpm:145,version:1})).digest('hex').slice(0,16);
  plans[id]={...plan,localHash:hash};
  jobs[hash]??={hash,script:plan.spokenText,nativeScript,voice:'Daniel',provider:'macos',wordsPerMinute:145,ids:[],mp3:path.join(CACHE,hash+'.mp3')};
  jobs[hash].ids.push(id);
  if(entry.profile?.wordList){jobs[hash].wordsPerMinute=Math.round(145*(100+entry.profile.ratePercent)/90);jobs[hash].wordPauseMs=entry.profile.pauseMs||600;}
}
write(path.join(CACHE,'jobs.json'),Object.values(jobs));
if(args.generate){
  if(scopeName==='picture'&&!fs.existsSync(path.join(CACHE,'picture-context.wav'))){
    // Neutral context for recognizing very short clips; never installed.
    const carrier=path.join(CACHE,'picture-context');
    fs.writeFileSync(carrier+'.txt','Look at the picture.');
    execFileSync('say',['-v','Daniel','-r','145','-f',carrier+'.txt','-o',carrier+'.aiff'],{stdio:'pipe'});
    execFileSync('ffmpeg',['-hide_banner','-loglevel','error','-y','-i',carrier+'.aiff','-af','apad=pad_dur=0.25','-ac','1','-ar','16000',carrier+'.wav'],{stdio:'pipe'});
  }
  if(scopeName==='roman'&&!fs.existsSync(path.join(CACHE,'letter-context.wav'))){
    // This neutral carrier is used only by recognition, never installed in the book.
    const carrier=path.join(CACHE,'letter-context');
    fs.writeFileSync(carrier+'.txt','The letter is.');
    execFileSync('say',['-v','Daniel','-r','145','-f',carrier+'.txt','-o',carrier+'.aiff'],{stdio:'pipe'});
    execFileSync('ffmpeg',['-hide_banner','-loglevel','error','-y','-i',carrier+'.aiff','-af','apad=pad_dur=0.25','-ac','1','-ar','16000',carrier+'.wav'],{stdio:'pipe'});
  }
  let created=0;
  for(const job of Object.values(jobs)){
    if(args.id&&!job.ids.some(id=>args.id.includes(id)))continue;
    if(fs.existsSync(job.mp3)&&fs.existsSync(path.join(CACHE,job.hash+'.json')))continue;
    const aiff=path.join(CACHE,job.hash+'.aiff');const script=path.join(CACHE,job.hash+'.txt');
    // Native speech directives add teaching pauses without changing transcripts.
    fs.writeFileSync(script,job.nativeScript);
    execFileSync('say',['-v','Daniel','-r','145','-f',script,'-o',aiff],{stdio:'pipe'});
    execFileSync('ffmpeg',['-hide_banner','-loglevel','error','-y','-i',aiff,'-af','apad=pad_dur=0.25','-ac','1','-ar','24000','-b:a','96k',job.mp3],{stdio:'pipe'});
    const duration=Number(execFileSync('ffprobe',['-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',job.mp3],{encoding:'utf8'}).trim());
    if(!(duration>.25))throw new Error('Empty speech output; macOS speech services require execution outside the sandbox.');
    write(path.join(CACHE,job.hash+'.json'),{...job,duration,recognitionVerified:false,listeningReviewed:false});
    created++;console.log(`Generated ${created}: ${job.script}`);
  }
  console.log(`${created} new clips; ${Object.keys(jobs).length} distinct scripts serve ${scope.textIds.length} IDs.`);
}


if(args.install){
  const records={};const failures=[];const inheritedClockIds=[];const inheritedLabelIds=[];const inheritedLabelChecks={};
  if(scopeName==='roman'&&scope.existingIds?.length){
    const existing={...read(path.join(ROOT,'review/dash-recordings.json')),...read(path.join(ROOT,'review/time-recordings.json'))};
    for(const id of scope.existingIds){
      try{
        const entry=manifest.entries[id],plan=speechPlan(id,entry,manifest);
        if(existing[id].sourceHash!==plan.hash)throw new Error('Existing recording is stale');
        const previous=existing[id],batch=previous.filename.split('-')[0];
        const cache=read(path.join(ROOT,'.cache/review-audio',batch,previous.hash+'.json'));
        const candidates=[{model:previous.recognitionModel,text:previous.recognizedText},...Object.values(cache.recognitions||{})];
        let verified=null;
        for(const recognition of candidates){
          try{verified={...verifyLabelSpeech(plan,entry.profile,recognition.text),model:recognition.model,recognizedText:recognition.text};break;}catch{}
        }
        if(!verified)throw new Error('Existing number/letter could not be recognized');
        inheritedLabelChecks[id]=verified;inheritedLabelIds.push(id);
      }catch(error){failures.push({id,reason:error.message});}
    }
  }
  if(scopeName==='time'&&scope.existingDashIds?.length){
    const existing=read(path.join(ROOT,'review/dash-recordings.json'));
    for(const id of scope.existingDashIds){
      try{verifyClockSpeech(manifest.entries[id].displayText,existing[id].recognizedText);inheritedClockIds.push(id);}
      catch(error){failures.push({id,reason:error.message});}
    }
  }
  for(const [id,plan] of Object.entries(plans)){
    const file=path.join(CACHE,plan.localHash+'.json');
    if(!fs.existsSync(file)){failures.push({id,reason:'not generated'});continue;}
    const data=read(file);
    if(!data.recognition){failures.push({id,reason:'recognition not run'});continue;}
    try{
      const candidates=Object.values(data.recognitions||{current:data.recognition}).flatMap(recognition=>{
        try{
          if(scopeName==='time')verifyClockSpeech(manifest.entries[id].displayText,recognition.text);
          if(scopeName==='roman')verifyLabelSpeech(plan,manifest.entries[id].profile,recognition.text);
          const result=alignRecognizedWords(plan,recognition.words,data.duration);
          if(scopeName==='picture')verifyPictureSpeech(plan,recognition,result);
          if(scopeName==='content'&&!manifest.entries[id].profile.wordList)verifyContentSpeech(plan,recognition,result,scope.requiredPhrases?.[id]);
          if(scopeName==='content'&&manifest.entries[id].profile.wordList)verifyPracticePacing(plan,data);
          return [{recognition,result}];
        }catch{return [];}
      }).sort((a,b)=>a.result.recognitionWordDifferences-b.result.recognitionWordDifferences);
      if(!candidates.length){
        if(scopeName==='time')verifyClockSpeech(manifest.entries[id].displayText,data.recognition.text);
        if(scopeName==='roman')verifyLabelSpeech(plan,manifest.entries[id].profile,data.recognition.text);
        const result=alignRecognizedWords(plan,data.recognition.words,data.duration);
        if(scopeName==='picture')verifyPictureSpeech(plan,data.recognition,result);
        if(scopeName==='content'&&!manifest.entries[id].profile.wordList)verifyContentSpeech(plan,data.recognition,result,scope.requiredPhrases?.[id]);
        if(scopeName==='content'&&manifest.entries[id].profile.wordList)verifyPracticePacing(plan,data);
        throw new Error('No verified recognition candidate');
      }
      const {result,recognition}=candidates[0];
      records[id]={sourceHash:plan.hash,hash:plan.localHash,filename:`${scopeName}-daniel-${plan.localHash}.mp3`,duration:data.duration,
        voice:'Daniel',language:'en-GB',provider:'macos',script:plan.spokenText,wordTimestamps:result.timing,
        verification:result.transcriptExact?'exact speech-recognition transcript match':scopeName==='picture'?'description content checked by speech recognition; pronunciation requires listening review':`every ${scopeName==='time'?'clock time':scopeName==='roman'?'number/letter label':'dash'} verified by speech recognition; other words require listening review`,
        dashVerified:true,dashCount:result.dashCount,recognitionModel:recognition.model,recognizedText:recognition.text,
        transcriptExact:result.transcriptExact,recognitionWordDifferences:result.recognitionWordDifferences,
        timingMethod:result.transcriptExact?'recognized word intervals':'recognized word intervals with interpolation for unmatched words',listeningReviewed:false};
      if(scopeName==='time')Object.assign(records[id],{clocksVerified:true,clocks:verifyClockSpeech(manifest.entries[id].displayText,recognition.text)});
      if(scopeName==='roman')Object.assign(records[id],{labelsVerified:true,label:verifyLabelSpeech(plan,manifest.entries[id].profile,recognition.text),nativeScript:data.nativeScript,
        recognitionContext:recognition.recognitionContext||null,fullRecognition:recognition.fullRecognition||recognition.text});
      if(scopeName==='picture')Object.assign(records[id],{pictureContentVerified:true,...verifyPictureSpeech(plan,recognition,result),
        recognitionContext:recognition.recognitionContext||null,fullRecognition:recognition.fullRecognition||recognition.text});
      if(scopeName==='content'&&!manifest.entries[id].profile.wordList)Object.assign(records[id],{contentVerified:true,nativeScript:data.nativeScript,wordsPerMinute:data.wordsPerMinute,wordPauseMs:data.wordPauseMs||0,...verifyContentSpeech(plan,recognition,result,scope.requiredPhrases?.[id]),
        verification:result.transcriptExact?'exact speech-recognition transcript match':'content and required phrases checked by speech recognition; pronunciation requires listening review'});
      if(scopeName==='content'&&manifest.entries[id].profile.wordList)Object.assign(records[id],verifyPracticePacing(plan,data),{contentVerified:false,nativeScript:data.nativeScript,wordsPerMinute:data.wordsPerMinute,wordPauseMs:data.wordPauseMs,
        verification:'slower synthesis rate, individual word signals and intervening pauses verified; recognizer confuses some isolated practice words, so pronunciation remains unverified by listening',timingMethod:'measured isolated word signal intervals'});
    }catch(error){failures.push({id,script:plan.spokenText,reason:error.message});}
  }
  write(path.join(ROOT,`review/${scopeName}-audio-verification.json`),{scopeCount:scope.textIds.length,verifiedCount:Object.keys(records).length,inheritedClockIds,inheritedLabelIds,inheritedLabelChecks,failures});
  if(failures.length){console.log(JSON.stringify(failures.slice(0,25),null,2));throw new Error(`${failures.length} audio IDs did not pass recognition; nothing installed.`);}
  for(const record of Object.values(records))fs.copyFileSync(path.join(CACHE,record.hash+'.mp3'),path.join(LANG,'audio',record.filename));
  write(path.join(ROOT,`review/${scopeName}-recordings.json`),records);
  console.log(`Installed ${Object.keys(records).length} audio mappings backed by ${new Set(Object.values(records).map(r=>r.hash)).size} verified clips. Run generate.mjs --sync.`);
}
