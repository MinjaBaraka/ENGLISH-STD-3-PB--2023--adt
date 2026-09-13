import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const script=fs.readFileSync(new URL('../../assets/picture-narration.js',import.meta.url),'utf8');
function run(saved=null,cookie='',blocked=false){
  const writes=[];const document={cookie};
  const localStorage={getItem(){if(blocked)throw new Error('Unavailable');return saved;},setItem(k,v){if(blocked)throw new Error('Unavailable');writes.push([k,v]);}};
  vm.runInNewContext(script,{localStorage,document,location:{pathname:'/book/pg043_sec001.html'}});
  return {writes,cookie:document.cookie};
}
test('picture audio is on for a new reader, with a book-directory cookie',()=>{
  const result=run();assert.deepEqual(result.writes,[['describeImagesMode','true']]);assert.match(result.cookie,/Path=\/book\//);
});
test('an explicit reader choice in either storage system is retained',()=>{
  assert.deepEqual(run('false').writes,[]);assert.equal(run('false').cookie,'');
  assert.equal(run(null,'describeImagesMode=false').cookie,'describeImagesMode=false');
});
test('cookies provide the default when local storage is unavailable',()=>{
  assert.match(run(null,'',true).cookie,/describeImagesMode=true/);
});
