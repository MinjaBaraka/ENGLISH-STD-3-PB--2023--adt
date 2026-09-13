import test from 'node:test';
import assert from 'node:assert/strict';
import {speechPlan,timestamps} from './speech-plan.mjs';
const defaults={voice:'en-GB-SoniaNeural',defaultRatePercent:-10,audioFormat:'Audio24Khz96KBitRateMonoMp3'};
const plan=(text,profile={})=>speechPlan('example',{displayText:text,profile},defaults);

test('Roman numbers, activity letters, and the pronoun I remain distinct',()=>{
  assert.equal(plan('(iv) I eat.',{label:'roman'}).spokenText,'(four) I eat.');
  assert.match(plan('(c) Read.',{label:'letter'}).ssml,/<say-as interpret-as="characters">c<\/say-as>/);
  assert.equal(plan('I have a cat.').spokenText,'I have a cat.');
});
test('Roman standard references and uppercase numbering expand without changing printed tokens',()=>{
  const p=plan('Standards III–VI and Standard III.',{romanStandards:true});
  assert.equal(p.spokenText,'Standards three to six and Standard three.');
  assert.deepEqual(p.tokens,['Standards','III','VI','and','Standard','III']);
  assert.equal(plan('(IV) I eat.',{label:'roman'}).spokenText,'(four) I eat.');
});
test('blank metadata and underscores are spoken as dash without extra display tokens',()=>{
  const p=plan('She [[blank:item-1]] at _____ school.');
  assert.equal(p.spokenText,'She dash at dash school.');
  assert.deepEqual(p.tokens,['She','at','school']);
  assert.doesNotMatch(p.ssml,/blank:item/);
});
test('clock times have natural readings and retain original highlight tokens',()=>{
  const p=plan('05:30 am and 10:00 am');
  assert.equal(p.spokenText,"five thirty am and ten o'clock am");
  assert.deepEqual(p.tokens,['05','30','am','and','10','00','am']);
});
test('IPA headings synthesize sounds and syllabified spelling becomes a whole word',()=>{
  assert.match(plan('/ɪ/',{phoneme:'ɪ'}).ssml,/<phoneme alphabet="ipa" ph="ɪ">ɪ<\/phoneme>/);
  const p=plan('im-por-tant',{syllableWord:'important'});
  assert.equal(p.spokenText,'important');assert.deepEqual(p.tokens,['im-por-tant']);
});
test('authored pronunciation overrides preserve display tokens',()=>{
  const p=plan('im-por-tant',{syllableWord:'important',pronunciations:{important:'ɪmˈpɔːtənt'}});
  assert.match(p.ssml,/ph="ɪmˈpɔːtənt">important<\/phoneme>/);
  assert.deepEqual(p.tokens,['im-por-tant']);
});
test('repeat is 20 percent slower than the normal teaching rate',()=>{
  const normal=plan('Listen.');const repeat=plan('Listen.',{ratePercent:-28});
  assert.ok(Math.abs((1+repeat.ratePercent/100)/(1+normal.ratePercent/100)-.8)<1e-12);
});
test('timings map expansions and hidden cues to visible words without index drift',()=>{
  const p=plan('(iv) I [[blank:item-1]] at 05:30 am.',{label:'roman'});
  const marks={};let cursor=0;
  for(const group of p.groups){marks[group.mark+'s']=cursor;cursor+=.2;marks[group.mark+'e']=cursor;}
  const ts=timestamps(p,marks,cursor);
  assert.deepEqual(ts.map(t=>t.text),['iv','I','at','05','30','am']);
  assert.ok(ts.every(t=>t.end>t.start));
  delete marks[p.groups.find(g=>g.indices.length).mark+'s'];
  assert.throws(()=>timestamps(p,marks,cursor),/Invalid timing/);
});
test('timings cannot extend beyond the MP3 duration',()=>{
  const p=plan('Hello');
  const ts=timestamps(p,{g0s:0,g0e:1.04},1);
  assert.equal(ts[0].end,1);
  assert.throws(()=>timestamps(p,{g0s:0,g0e:1.2},1),/Invalid timing/);
});
