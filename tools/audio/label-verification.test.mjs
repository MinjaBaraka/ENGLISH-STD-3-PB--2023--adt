import test from 'node:test';
import assert from 'node:assert/strict';
import {speechPlan} from './speech-plan.mjs';
import {verifyLabelSpeech} from './label-verification.mjs';
const defaults={voice:'en-GB-SoniaNeural',defaultRatePercent:-10,audioFormat:'Audio24Khz96KBitRateMonoMp3'};
const verify=(text,profile,heard)=>verifyLabelSpeech(speechPlan('test',{displayText:text,profile},defaults),profile,heard);
test('Roman labels require the correct opening number and reject added announcements',()=>{
  assert.equal(verify('(iv) I eat.',{label:'roman'},'Four. I eat.').expected,'four');
  assert.equal(verify('(iv)',{label:'roman'},'4.').heard,'four');
  for(const heard of ['Roman numeral four.','Question four.','Five.','I eat.'])assert.throws(()=>verify('(iv) I eat.',{label:'roman'},heard));
});
test('Letter i and c remain letter names, not one and one hundred',()=>{
  assert.equal(verify('(i)',{label:'letter'},'I.').kind,'letter');
  assert.equal(verify('(c)',{label:'letter'},'See.').kind,'letter');
  assert.throws(()=>verify('(i)',{label:'letter'},'One.'));
  assert.throws(()=>verify('(c)',{label:'letter'},'One hundred.'));
});
test('Standard ranges must retain both numbers and the range connector',()=>{
  const p={romanStandards:true};
  assert.equal(verify('Standards III–VI',p,'Standards 3 to 6.').kind,'standard-reference');
  assert.equal(verify('Standards III–VI',p,'Standards 3-6.').kind,'standard-reference');
  assert.throws(()=>verify('Standards III–VI',p,'Standards six to three.'));
  assert.throws(()=>verify('Standard III. Standard III.',p,'Standard three.'));
});
