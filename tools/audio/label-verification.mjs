import {words,number} from './speech-plan.mjs';
const normalized = token => /^\d+$/.test(token)&&+token<100?number(+token):token.toLowerCase();
const letterNames={a:['a','ay'],b:['b','be','bee'],c:['c','see','sea'],d:['d','dee'],e:['e','ee'],f:['f','eff'],g:['g','gee'],h:['h','aitch'],i:['i','eye']};
const numberHomophones={one:['one','won'],two:['two','to','too'],four:['four','for'],eight:['eight','ate']};

export function verifyLabelSpeech(plan,profile,recognizedText){
  if(/\broman\b|\bnumeral\b/i.test(recognizedText))throw new Error('Recording says Roman/numeral: '+recognizedText);
  const expected=words(plan.spokenText).map(w=>normalized(w[0]));
  const heard=words(recognizedText.replace(/^(\d{1,2})-(?=[A-Za-z])/,'$1 ').replace(/\b(\d+)[–—-](\d+)\b/g,'$1 to $2')).map(w=>normalized(w[0]));
  if(profile.label){
    const valid=profile.label==='letter'?(letterNames[expected[0]]||[expected[0]]):(numberHomophones[expected[0]]||[expected[0]]);
    if(!valid.includes(heard[0]))throw new Error(`Expected opening ${profile.label} ${expected[0]}, heard: ${recognizedText}`);
    return {kind:profile.label,expected:expected[0],heard:heard[0]};
  }
  if(profile.romanStandards){
    const references=[...plan.spokenText.matchAll(/\bStandards? (\w+)(?: to (\w+))?/g)].map(m=>m[0].toLowerCase());
    const actual=[...heard.join(' ').matchAll(/\bstandards? (\w+)(?: to (\w+))?/g)].map(m=>m[0]);
    if(!references.length||JSON.stringify(references)!==JSON.stringify(actual))throw new Error('Standard number omitted or incorrect: '+recognizedText);
    return {kind:'standard-reference',expected:references};
  }
  // Some Easy Read instructions omit the activity label deliberately.
  return {kind:'unlabelled-easy-read'};
}
