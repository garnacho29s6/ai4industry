// Static contract, not a browser test.
const fs=require('fs'),assert=require('assert');
const js=fs.readFileSync('image_app/web/app.js','utf8');
const html=fs.readFileSync('image_app/web/index.html','utf8');
assert(!/codemirror|tesseract|type="file"/i.test(html));
assert(!/getWorker\(|runOCR\(|\/api\/parse/.test(js));
assert(js.includes("fetch('/api/text'"));
assert(js.includes('JSON.stringify({raw})'));
assert(js.includes("getData('text/plain')"));
assert(js.includes("if($('auto').checked)send()"));
assert(js.includes('if(busy||!input.value.trim())return'));
assert(/id="auto"[^>]*checked/.test(html));
assert(js.includes('textContent=value'));
console.log('BTC UI STATIC CONTRACT PASS');
