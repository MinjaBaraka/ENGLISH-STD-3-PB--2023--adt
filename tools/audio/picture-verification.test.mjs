import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyPictureSpeech} from './picture-verification.mjs';
test('a different or silent picture description cannot pass',()=>{
  const p={spokenText:'A grey donkey.',tokens:['A','grey','donkey']};
  assert.equal(verifyPictureSpeech(p,{text:'A grey donkey.',words:[{}]},{recognitionWordDifferences:0}).contentWordCoverage,1);
  assert.throws(()=>verifyPictureSpeech(p,{text:'A grey cat.',words:[{}]},{recognitionWordDifferences:1}));
  assert.throws(()=>verifyPictureSpeech(p,{text:'',words:[]},{recognitionWordDifferences:3}));
});
test('matching vocabulary in a substantially different sentence is rejected',()=>{
  const spokenText='A girl in school uniform walks to school.';
  assert.throws(()=>verifyPictureSpeech({spokenText,tokens:spokenText.split(' ')},{text:'A girl in school uniform walks to school, while a dragon chases everyone through the town.',words:[{}]},{recognitionWordDifferences:0}));
});
test('hyphens and equivalent compound spacing retain picture content',()=>{
  for(const [spokenText,text] of [
    ['Two people at a table-tennis table.','Two people at a table tennis table.'],
    ['A housefly.','A house fly.'],['Girls with a netball.','Girls with a net ball.']
  ])assert.equal(verifyPictureSpeech({spokenText,tokens:spokenText.split(' ')},{text,words:[{}]},{recognitionWordDifferences:2}).contentWordCoverage,1);
});
