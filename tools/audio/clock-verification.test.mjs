import {test} from 'node:test';
import assert from 'node:assert/strict';
import {verifyClockSpeech} from './clock-verification.mjs';
import {speechPlan} from './speech-plan.mjs';
import {danielScript} from './daniel-script.mjs';
test('clock recognition accepts spoken words and transcribed digits',()=>{
  assert.equal(verifyClockSpeech('05:30 am','five thirty A. M.').length,1);
  assert.equal(verifyClockSpeech('09:20 am','9:20 a.m. attends the third period').length,1);
  assert.equal(verifyClockSpeech('05:30 am','5:30am').length,1);
  assert.equal(verifyClockSpeech('03:50 pm','350 PM').length,1);
  assert.equal(verifyClockSpeech('06:00 am',"six o’clock am").length,1);
});
test('wrong minutes, period, omitted time and reversed range fail',()=>{
  for(const heard of ['five fifty am','five thirty pm','gets up'])assert.throws(()=>verifyClockSpeech('05:30 am',heard),/Clock not verified/);
  assert.throws(()=>verifyClockSpeech('08:00 am to 04:00 pm','four pm to eight am'),/Clock not verified/);
});
test('the local narrator spells clock suffixes while preserving the pronoun am',()=>{
  const p=speechPlan('time',{displayText:'I am awake at 05:30 am and home at 03:10 pm.'},{voice:'en-GB-SoniaNeural',defaultRatePercent:-10,audioFormat:'mp3'});
  assert.equal(danielScript(p.spokenText,p.groups),'I am awake at five thirty a. m. and home at three ten p. m..');
});
