// Keep native speech directives separate from the displayed/spoken transcript.
export function danielScript(text,groups,profile={}){
  if(groups)text=groups.map(g=>g.characters?g.text.trim().split('').join('. ')+'.':g.text).join('');
  if(profile.wordList){
    const rate=Math.round(145*(100+(profile.ratePercent??-10))/90);
    return `[[rate ${rate}]] `+text.split(/[,\n]+/).map(word=>word.trim()).filter(Boolean).join(`. [[slnc ${profile.pauseMs||600}]] `)+'.';
  }
  if(profile.label){
    const match=text.match(/^\s*\(?([A-Za-z]+)\.?\)?\s*/);
    if(match){
      const names={a:'A',b:'bee',c:'see',d:'dee',e:'E',f:'eff',g:'gee',h:'aitch',i:'eye'};
      const label=profile.label==='letter'?`[[slnc 200]] [[rate 100]] ${names[match[1].toLowerCase()]||match[1].toUpperCase()}. [[rate 145]]`:match[1]+'.';
      text=label+' [[slnc 450]] '+text.slice(match[0].length);
    }
  }
  return text.replace(/\bdash\b/gi,profile.label?'. [[slnc 350]] [[rate 120]] dash. [[rate 145]] [[slnc 450]]':'[[slnc 200]] dash [[slnc 300]]')
    .replace(/\b(o'clock) ([ap])m\b/gi,'$1 $2. m.');
}
