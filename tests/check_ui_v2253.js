// Pure JS check of autocomplete matching and keyboard bindings. No browser claims.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const app=fs.readFileSync('image_app/web/app.js','utf8');
const rules=JSON.parse(fs.readFileSync('tests/math_rules.json','utf8'));
const start=app.indexOf('function editDistance('),end=app.indexOf('function getHints(');
assert(start>=0&&end>start);
const context=vm.createContext({rules});
vm.runInContext(app.slice(start,end),context);
for(const c of ['e','s','m','a','b']){
 const result=vm.runInContext(`match(${JSON.stringify(c)})`,context);
 assert(result.length>0,c);
 assert(result.every(r=>[r.key,...r.aliases].some(x=>x.startsWith(c))),c);
}
assert(vm.runInContext("match('e').some(r=>r.key==='epsilon')",context));
assert(!app.slice(app.indexOf('async function send()'),app.indexOf('async function copy()')).includes('confirm('));
assert(!app.includes("e.key==='Tab'&&reviewing"));
assert(!app.includes('if(auto&&marks.length)nextReview()'));
assert(app.includes("c.execCommand('newlineAndIndent')"));
assert(app.includes('ocr-risk'));
console.log('UI STATIC/JS CONTRACT PASS');
