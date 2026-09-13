import {number} from './speech-plan.mjs';
export function clocks(text){
  return [...text.matchAll(/\b(\d{1,2}):(\d{2})\s*([ap]m)\b/gi)].map(m=>({hour:+m[1],minute:+m[2],period:m[3].toLowerCase()}));
}
export function normalizeClockSpeech(text){
  return text.toLowerCase()
    .replace(/\b([ap])\.?\s*m\b\.?/g,'$1m')
    .replace(/\b(\d{1,2})(\d{2})\s*([ap]m)\b/g,(all,h,m,p)=>+h>=1&&+h<=12&&+m<60?number(+h)+(+m?' '+number(+m):'')+' '+p:all)
    .replace(/\b(\d{1,2})[:.](\d{2})(?=\s*(?:am|pm)\b)/g,(_,h,m)=>number(+h)+(+m?' '+number(+m):'')+' ')
    .replace(/\bo[’']?\s*clock\b/g,' ')
    .replace(/\b\d{1,2}\b/g,n=>number(+n))
    .replace(/[^a-z\s]/g,' ').replace(/\s+/g,' ').trim();
}
export function verifyClockSpeech(display,recognized){
  const expected=clocks(display),heard=' '+normalizeClockSpeech(recognized)+' ';
  let cursor=0;
  for(const c of expected){
    const phrase=' '+number(c.hour)+(c.minute?' '+number(c.minute):'')+' '+c.period+' ';
    const start=heard.indexOf(phrase,cursor);
    if(start<0)throw new Error(`Clock not verified: ${c.hour}:${String(c.minute).padStart(2,'0')} ${c.period}; heard: ${recognized}`);
    cursor=start+phrase.length-1;
  }
  return expected;
}
