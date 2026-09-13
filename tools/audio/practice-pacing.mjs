export function verifyPracticePacing(plan,data){
  const segments=data.recognitions?.['base.en/tiny.en+isolated-word-context']?.segments;
  if(data.wordsPerMinute!==116||data.wordPauseMs!==600||!data.nativeScript.startsWith('[[rate 116]] '))throw new Error('Practice recording has the wrong teaching pace');
  if(!segments||segments.length!==plan.tokens.length)throw new Error('Practice word signal count does not match the displayed list');
  const intervals=segments.map(segment=>segment.sourceInterval);
  if(intervals.some(([start,end])=>!(start>=0&&end>start&&end<=data.duration)))throw new Error('Invalid practice signal interval');
  const pauses=intervals.slice(1).map(([start],index)=>start-intervals[index][1]);
  if(pauses.some(gap=>gap<.4))throw new Error('Missing pause between practice words');
  return {practicePacingVerified:true,minimumMeasuredPause:Math.min(...pauses),wordTimestamps:plan.tokens.map((text,index)=>({text,start:intervals[index][0],end:intervals[index][1]}))};
}
