import {words} from './speech-plan.mjs';
const stop=new Set('a an the is are was were of to in on at with and or for his her their its by from as while'.split(' '));
export function verifyPictureSpeech(plan,recognition,result){
  // Recognizers may write compounds as separate words. These forms name the
  // same objects and must not turn an otherwise exact description into a miss.
  const tokens=s=>words(s.toLowerCase().replace(/[-–—]/g,' ')
    .replace(/\bhousefly\b/g,'house fly').replace(/\bnetball\b/g,'net ball')
    .replace(/\bballpoint\b/g,'ball point').replace(/\bschoolchildren\b/g,'school children')).map(w=>w[0]);
  const expected=tokens(plan.spokenText).filter(w=>!stop.has(w));
  const heard=tokens(recognition.text);
  const normalized=word=>word.replace(/s$/,'');
  const matched=expected.filter(w=>heard.some(h=>normalized(h)===normalized(w)));
  const coverage=expected.length?matched.length/expected.length:0;
  const fullExpected=tokens(plan.spokenText);
  let previous=Array.from({length:heard.length+1},(_,i)=>i);
  for(let i=1;i<=fullExpected.length;i++){
    const row=[i];
    for(let j=1;j<=heard.length;j++)row[j]=Math.min(row[j-1]+1,previous[j]+1,previous[j-1]+(fullExpected[i-1]===heard[j-1]?0:1));
    previous=row;
  }
  const normalizedWordDifferences=previous[heard.length];
  // This checks recognisable description content; it does not certify every
  // pronunciation or claim a human listening review.
  if(!recognition.words.length||coverage<.8||normalizedWordDifferences>Math.max(2,fullExpected.length*.35))
    throw new Error(`Description recognition coverage ${(coverage*100).toFixed(0)}%: ${recognition.text}`);
  return {contentWordCoverage:coverage,matchedContentWords:matched.length,expectedContentWords:expected.length,normalizedWordDifferences};
}
