import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyPracticePacing} from './practice-pacing.mjs';
test('practice pacing requires the slower rate and a distinct signal for every word',()=>{
 const plan={tokens:['ship','lip']};
 const data={wordsPerMinute:116,wordPauseMs:600,nativeScript:'[[rate 116]] ship. [[slnc 600]] lip.',duration:3,recognitions:{'base.en/tiny.en+isolated-word-context':{segments:[{sourceInterval:[.1,.6]},{sourceInterval:[1.3,1.8]}]}}};
 assert.equal(verifyPracticePacing(plan,data).practicePacingVerified,true);
 assert.throws(()=>verifyPracticePacing(plan,{...data,wordsPerMinute:145}));
 assert.throws(()=>verifyPracticePacing({tokens:['ship','lip','put']},data));
 data.recognitions['base.en/tiny.en+isolated-word-context'].segments[1].sourceInterval=[.7,1.2];
 assert.throws(()=>verifyPracticePacing(plan,data));
});
