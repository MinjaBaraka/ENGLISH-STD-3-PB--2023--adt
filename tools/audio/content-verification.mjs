import {words} from './speech-plan.mjs';

const normalize=text=>words(text.toLowerCase()).map(word=>word[0]).join(' ');

export function verifyContentSpeech(plan,recognition,result,requiredPhrases=[]){
  const count=words(plan.spokenText).length;
  // Short announcements must match exactly. Longer prose allows at most five
  // percent recognition differences, with every requested key phrase present.
  const allowedDifferences=count<20?0:Math.floor(count*.05);
  if(!recognition.words.length||result.recognitionWordDifferences>allowedDifferences)
    throw new Error(`Content recognition mismatch: ${recognition.text}`);
  const heard=` ${normalize(recognition.text)} `;
  for(const phrase of requiredPhrases){
    if(!heard.includes(` ${normalize(phrase)} `))throw new Error(`Missing required phrase: ${phrase}`);
  }
  return {requiredPhrasesVerified:requiredPhrases,allowedRecognitionDifferences:allowedDifferences};
}
