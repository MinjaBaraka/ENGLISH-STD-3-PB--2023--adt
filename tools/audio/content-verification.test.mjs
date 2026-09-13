import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyContentSpeech} from './content-verification.mjs';

test('column announcements reject missing or wrong column names',()=>{
  const plan={spokenText:'First column.'};
  assert.doesNotThrow(()=>verifyContentSpeech(plan,{text:'First column.',words:[{},{}]},{recognitionWordDifferences:0}));
  for(const text of ['Column.','Second column.'])assert.throws(()=>verifyContentSpeech(plan,{text,words:[{}]},{recognitionWordDifferences:1}));
});

test('revised prose requires using sign language even within recognition tolerance',()=>{
  const plan={spokenText:'Conjunctions are words used to join words or sentences together. You will practise connecting ideas orally or using sign language and in writing.'};
  const words=Array(24).fill({});
  assert.doesNotThrow(()=>verifyContentSpeech(plan,{text:plan.spokenText,words},{recognitionWordDifferences:0},['using sign language']));
  assert.throws(()=>verifyContentSpeech(plan,{text:plan.spokenText.replace('using ','in '),words},{recognitionWordDifferences:1},['using sign language']));
});
