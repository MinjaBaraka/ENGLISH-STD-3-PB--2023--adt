import {test} from 'node:test';
import assert from 'node:assert/strict';
import {danielScript} from './daniel-script.mjs';
test('Roman number labels get a clear pause while the pronoun I stays in the sentence',()=>{
  assert.equal(danielScript('(four) I eat.',undefined,{label:'roman'}),'four. [[slnc 450]] I eat.');
  assert.equal(danielScript('(d.) Read.',undefined,{label:'letter'}),'[[slnc 200]] [[rate 100]] dee. [[rate 145]] [[slnc 450]] Read.');
});
test('the pronoun phrase I am is preserved while a clock suffix is spelled',()=>{
  assert.equal(danielScript("I am awake at six o'clock am."),"I am awake at six o'clock a. m..");
  assert.equal(danielScript('I am'),'I am');
});
test('each dash gets a teaching pause without changing other words',()=>{
  assert.equal(danielScript('She dash on dash.'),'She [[slnc 200]] dash [[slnc 300]] on [[slnc 200]] dash [[slnc 300]].');
});
test('practice lists use 80 percent teaching speed with a pause between every word',()=>{
  assert.equal(danielScript('ship, lip, put',undefined,{wordList:true,ratePercent:-28,pauseMs:600}),'[[rate 116]] ship. [[slnc 600]] lip. [[slnc 600]] put.');
});
