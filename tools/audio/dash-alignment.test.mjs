import {test} from 'node:test';
import assert from 'node:assert/strict';
import {speechPlan} from './speech-plan.mjs';
import {alignRecognizedWords} from './dash-alignment.mjs';
const plan=text=>speechPlan('test',{displayText:text},{voice:'en-GB-SoniaNeural',defaultRatePercent:-10,audioFormat:'mp3'});
const heard=text=>text.split(' ').map((word,i)=>({word,start:i*.3,end:(i+1)*.3}));
test('two audible blanks keep later displayed words at their own timestamps',()=>{
  const result=alignRecognizedWords(plan('She [[blank:a]] on [[blank:b]].'),heard('She dash on dash'),2);
  assert.equal(result.dashCount,2);
  assert.deepEqual(result.timing.map(t=>t.text),['She','on']);
  assert.equal(result.timing[1].start,.6);
  assert.equal(result.transcriptExact,true);
});
test('a missing or altered dash fails installation',()=>{
  for(const text of ['She on dash','She dashed on dash','She dash on dash dash'])
    assert.throws(()=>alignRecognizedWords(plan('She [[blank:a]] on [[blank:b]].'),heard(text),3),/dash mismatch/);
});
test('a recognition spelling difference is recorded without claiming exact transcription',()=>{
  const result=alignRecognizedWords(plan('Japheti [[blank:a]] today.'),heard('Jafiti dash today'),2);
  assert.equal(result.dashCount,1);
  assert.equal(result.transcriptExact,false);
  assert.equal(result.recognitionWordDifferences,1);
  assert.equal(result.timing.length,2);
});
test('unmatched ordinary words get bounded interpolated timing',()=>{
  const result=alignRecognizedWords(plan('My younger sister [[blank:a]].'),heard('My sister dash'),2);
  assert.equal(result.transcriptExact,false);
  assert.ok(result.timing.every(t=>t.start>=0&&t.start<=t.end&&t.end<=2));
});
test('both spoken clock suffix letters share the printed am token',()=>{
  const result=alignRecognizedWords(plan('05:30 am'),heard('five thirty A M'),2);
  assert.equal(result.transcriptExact,true);
  assert.equal(result.timing[2].start,.6);
  assert.equal(result.timing[2].end,1.2);
});
test('recognizer clock punctuation does not give the hour and minute overlapping intervals',()=>{
  const result=alignRecognizedWords(plan('03:50 pm'),[{word:'3:50',start:0,end:1},{word:'PM',start:1,end:1.5}],2);
  assert.equal(result.transcriptExact,true);
  assert.equal(result.timing[0].end,result.timing[1].start);
  assert.ok(result.timing[0].end<result.timing[1].end);
});
test('a fused minute and am suffix retain separate, nonzero highlights',()=>{
  const result=alignRecognizedWords(plan('06:30 am'),[{word:'6.',start:0,end:.3},{word:'30am',start:.3,end:1.3}],2);
  assert.equal(result.transcriptExact,true);
  assert.ok(result.timing[1].end>result.timing[1].start);
  assert.equal(result.timing[1].end,result.timing[2].start);
});
