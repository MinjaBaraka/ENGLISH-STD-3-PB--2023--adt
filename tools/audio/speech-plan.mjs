import { createHash } from 'node:crypto';

// Exact token pattern used by the existing reader's word highlighter.
export const words = text => [...text.matchAll(/[\p{L}\p{N}\p{M}]+(?:[’'-][\p{L}\p{N}\p{M}]+)*/gu)];
const escape = text => text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const small = ['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen'];
export function number(n) {
  if (n<20) return small[n];
  const tens=['','','twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety'];
  if(n<100)return tens[Math.floor(n/10)]+(n%10?' '+small[n%10]:'');
  throw new Error(`Unexpected textbook number: ${n}`);
}
function roman(text) {
  const values={i:1,v:5,x:10,l:50,c:100,d:500,m:1000};let total=0;
  for(let i=0;i<text.length;i++) total+=values[text[i]]*(values[text[i]]<values[text[i+1]]?-1:1);
  return total;
}

export function speechPlan(id, entry, manifest) {
  const profile=entry.profile||{};
  const raw=entry.displayText.replace(/\\n/g,'\n');
  // Blanks do not appear in the reader's textContent after hydration. Keep
  // their spoken cue, but give it no visible word index.
  const blankPattern=/\[\[blank:[^\]]+\]\]|_{2,}/g;
  const display=raw.replace(blankPattern,'');
  const tokens=words(display);
  const ranges=[];
  let cursor=0, removed=0;
  for(const m of raw.matchAll(blankPattern)){
    ranges.push({start:m.index-removed,end:m.index-removed,spoken:'dash',hidden:true});
    removed+=m[0].length;
  }
  const label=profile.label && raw.match(/^\s*\(?([a-z]+)\)?(?=\s|$|[.)])/i);
  if(label){
    const start=display.indexOf(label[1]);
    ranges.push({start,end:start+label[1].length,spoken:profile.label==='roman'?number(roman(label[1].toLowerCase())):label[1],characters:profile.label==='letter'});
  }
  if(profile.romanStandards)for(const match of display.matchAll(/\bStandards? ([IVX]+)(?:([–—-])([IVX]+))?\b/g)){
    const start=match.index+match[0].indexOf(match[1]);
    ranges.push({start,end:start+match[1].length,spoken:number(roman(match[1].toLowerCase()))});
    if(match[3]){
      const dash=start+match[1].length;
      ranges.push({start:dash,end:dash+1,spoken:' to '});
      ranges.push({start:dash+1,end:dash+1+match[3].length,spoken:number(roman(match[3].toLowerCase()))});
    }
  }
  for(const match of display.matchAll(/\b(\d{1,2}):(\d{2})\s*([ap]m)\b/gi)){
    const start=match.index;const minute=Number(match[2]);
    ranges.push({start,end:start+match[1].length,spoken:number(Number(match[1]))});
    ranges.push({start:start+match[1].length,end:start+match[1].length+1,spoken:' '});
    ranges.push({start:start+match[1].length+1,end:start+match[1].length+3,spoken:minute===0?"o'clock":(minute<10?'oh ':'')+number(minute)});
    const suffix=start+match[0].length-match[3].length;
    ranges.push({start:suffix,end:suffix+2,spoken:match[3].toLowerCase(),characters:true});
  }
  if(profile.syllableWord) ranges.push({start:0,end:display.length,spoken:profile.syllableWord});
  if(profile.phoneme) ranges.push({start:0,end:display.length,spoken:profile.phoneme,phoneme:profile.phoneme});
  ranges.sort((a,b)=>a.start-b.start||Number(b.hidden)-Number(a.hidden));
  const chunks=[];
  function ordinary(start,end){
    if(end<=start)return;
    const substring=display.slice(start,end);
    let pos=start;
    for(const word of words(substring)){
      const absolute=start+word.index;
      if(absolute>pos)chunks.push({start:pos,end:absolute,spoken:display.slice(pos,absolute)});
      chunks.push({start:absolute,end:absolute+word[0].length,spoken:word[0]});pos=absolute+word[0].length;
    }
    if(pos<end)chunks.push({start:pos,end,spoken:display.slice(pos,end)});
  }
  for(const r of ranges){
    if(r.start<cursor)throw new Error(`Overlapping speech overrides for ${id}`);
    ordinary(cursor,r.start);chunks.push(r);cursor=r.end;
  }
  ordinary(cursor,display.length);
  let spokenText='',inner='';const groups=[];
  for(const [i,chunk]of chunks.entries()){
    const indices=tokens.map((t,n)=>({t,n})).filter(({t})=>t.index>=chunk.start&&t.index<chunk.end).map(({n})=>n);
    let text=chunk.hidden?' '+chunk.spoken+' ':chunk.spoken;
    // Slash-separated alternatives are spoken as alternatives; phoneme slashes
    // are handled by the explicit sound profile above.
    if(!chunk.phoneme)text=text.replace(/\//g,' or ');
    spokenText+=chunk.hidden?' dash ':text;
    let body=escape(text);
    if(chunk.characters)body=`<say-as interpret-as="characters">${body}</say-as>`;
    if(chunk.phoneme)body=`<phoneme alphabet="ipa" ph="${escape(chunk.phoneme)}">${escape(chunk.phoneme)}</phoneme>`;
    else if(profile.pronunciations?.[text])body=`<phoneme alphabet="ipa" ph="${escape(profile.pronunciations[text])}">${escape(text)}</phoneme>`;
    const mark=`g${i}`;
    inner+=`<bookmark mark="${mark}s"/>${body}<bookmark mark="${mark}e"/>`;
    groups.push({mark,indices,text,hidden:!!chunk.hidden,characters:!!chunk.characters});
    if(profile.wordList && /[,\n]/.test(text))inner+=`<break time="${profile.pauseMs||600}ms"/>`;
    else if(profile.linePauseMs && /\n/.test(text))inner+=`<break time="${profile.linePauseMs}ms"/>`;
    else if(profile.sentencePauseMs && /[.!?]/.test(text))inner+=`<break time="${profile.sentencePauseMs}ms"/>`;
  }
  const rate=profile.ratePercent??manifest.defaultRatePercent;
  const ssml=`<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-GB"><voice name="${escape(manifest.voice)}"><prosody rate="${rate}%">${inner}</prosody></voice></speak>`;
  const hash=createHash('sha256').update(JSON.stringify({ssml,display,format:manifest.audioFormat,version:1})).digest('hex').slice(0,16);
  return {id,ssml,hash,spokenText:spokenText.replace(/\s+/g,' ').trim(),display,tokens:tokens.map(t=>t[0]),groups,ratePercent:rate};
}

export function timestamps(plan, bookmarks, duration) {
  const result=plan.tokens.map(text=>({text,start:null,end:null}));
  for(const group of plan.groups){
    if(!group.indices.length)continue;
    const start=bookmarks[group.mark+'s'];const rawEnd=bookmarks[group.mark+'e'];
    if(!Number.isFinite(start)||!Number.isFinite(rawEnd)||start<0||start>duration||rawEnd<start||rawEnd>duration+.15)throw new Error(`Invalid timing for ${plan.id}/${group.mark}`);
    const end=Math.min(rawEnd,duration);
    // Ordinary groups contain exactly one display token. Rare multi-token
    // phonetic aliases share the audible interval without shifting later indices.
    group.indices.forEach((idx,i)=>{result[idx].start=start+(end-start)*i/group.indices.length;result[idx].end=start+(end-start)*(i+1)/group.indices.length;});
  }
  if(result.some(t=>t.start===null||t.end===null))throw new Error(`Unaligned display token in ${plan.id}`);
  for(let i=1;i<result.length;i++)if(result[i].start<result[i-1].start)throw new Error(`Non-monotonic timing in ${plan.id}`);
  return result;
}
