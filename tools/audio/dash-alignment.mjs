import {words,number} from './speech-plan.mjs';

function normalize(token){
  token=token.toLowerCase().replace(/[’]/g,"'");
  if(/^\d+$/.test(token)&&Number(token)<100)return number(Number(token));
  return token;
}

export function alignRecognizedWords(plan,recognized,duration){
  const expected=[];
  plan.groups.forEach((g,group)=>words(g.text).forEach(w=>expected.push({text:w[0],group})));
  const heard=recognized.flatMap(w=>{
    const text=(/^\s*[-–—_]+\s*$/.test(w.word)?'dash':w.word).replace(/(\d)([ap])\.?m\b/gi,'$1 $2m').replace(/\b(\d+)[–—-](\d+)\b/g,'$1 to $2');
    const tokens=words(text);
    return tokens.map((t,i)=>({text:t[0],start:w.start+(w.end-w.start)*i/tokens.length,end:w.start+(w.end-w.start)*(i+1)/tokens.length}));
  });
  // A.M./P.M. may arrive as separate recognition words. They highlight the
  // single printed am/pm token together, including both spoken letter names.
  for(let k=0;k<heard.length-1;k++){
    if(/^[ap]$/i.test(heard[k].text)&&/^m$/i.test(heard[k+1].text))
      heard.splice(k,2,{text:heard[k].text.toLowerCase()+'m',start:heard[k].start,end:heard[k+1].end});
  }
  for(let k=0;k<heard.length-1;k++){
    const clock=heard[k].text.match(/^(\d{1,2})(\d{2})$/);
    if(clock&&+clock[1]>=1&&+clock[1]<=12&&+clock[2]<60&&/^[ap]m$/i.test(heard[k+1].text)){
      const word=heard[k],middle=(word.start+word.end)/2;
      heard.splice(k,1,{text:clock[1],start:word.start,end:middle},{text:clock[2],start:middle,end:word.end});k++;
    }
  }
  const n=expected.length,m=heard.length;
  const dp=Array.from({length:n+1},()=>Array(m+1).fill(0));
  for(let i=0;i<=n;i++)dp[i][0]=i;
  for(let j=0;j<=m;j++)dp[0][j]=j;
  for(let i=1;i<=n;i++)for(let j=1;j<=m;j++)dp[i][j]=Math.min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(normalize(expected[i-1].text)===normalize(heard[j-1].text)?0:1));
  const pairs=[];let i=n,j=m;
  while(i||j){
    const same=i&&j&&normalize(expected[i-1].text)===normalize(heard[j-1].text);
    if(i&&j&&dp[i][j]===dp[i-1][j-1]+(same?0:1)){pairs.push([--i,--j,!!same]);}
    else if(i&&dp[i][j]===dp[i-1][j]+1){pairs.push([--i,null,false]);}
    else {j--;}
  }
  const expectedDash=expected.filter(w=>normalize(w.text)==='dash').length;
  const exactDash=pairs.filter(([a,b,same])=>same&&normalize(expected[a].text)==='dash').length;
  const heardDash=heard.filter(w=>normalize(w.text)==='dash').length;
  if(exactDash!==expectedDash||heardDash!==expectedDash)throw new Error(`dash mismatch ${exactDash}/${expectedDash} (heard ${heardDash}): ${heard.map(w=>w.text).join(' ')}`);
  // Recognition occasionally misspells names or merges ordinary words. Keep
  // those differences explicit; only the dash claim is acoustically verified.
  const intervals=expected.map((_,a)=>{
    const pair=pairs.find(p=>p[0]===a&&p[1]!==null);
    return pair?{start:heard[pair[1]].start,end:heard[pair[1]].end}:null;
  });
  for(let a=0;a<n;){
    if(intervals[a]){a++;continue;}
    let b=a;while(b<n&&!intervals[b])b++;
    const start=a?intervals[a-1].end:0,end=b<n?Math.max(start,intervals[b].start):duration;
    for(let k=a;k<b;k++)intervals[k]={start:start+(end-start)*(k-a)/(b-a),end:start+(end-start)*(k-a+1)/(b-a)};
    a=b;
  }
  const timing=plan.tokens.map(text=>({text,start:null,end:null}));
  for(const [group,g] of plan.groups.entries()){
    if(!g.indices.length)continue;
    const matched=expected.flatMap((e,a)=>e.group===group?[intervals[a]]:[]);
    if(!matched.length)throw new Error('No recognized timing for '+g.text);
    const start=Math.min(...matched.map(w=>w.start)),end=Math.min(duration,Math.max(...matched.map(w=>w.end)));
    g.indices.forEach((idx,k)=>{timing[idx].start=start+(end-start)*k/g.indices.length;timing[idx].end=start+(end-start)*(k+1)/g.indices.length;});
  }
  if(timing.some(w=>w.start===null||w.end===null||w.start<0||w.end>duration))throw new Error('Invalid aligned timing');
  return {timing,transcriptExact:dp[n][m]===0,recognitionWordDifferences:dp[n][m],dashCount:exactDash};
}
