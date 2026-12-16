"""Chromium DOM interaction with mocked fetch; no real HTTP or GPU claim."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
Q='Câu hỏi: Ví dụ (N)-PDU?\nĐáp án:\nA. Một\nB. Hai\nC. Ba\nD. Bốn'
MOCK='''window.calls=[];window.mockDelay=200;window.fetch=async (url,opts)=>{if(url==='/health/ready')return {ok:true,json:async()=>({ready:true})};if(url!=='/api/text')throw Error('Unexpected route '+url);const d=JSON.parse(opts.body);window.calls.push(d);await new Promise(r=>setTimeout(r,window.mockDelay));window.responseAt=performance.now();if(d.raw.includes('ERROR'))return {ok:false,json:async()=>({detail:'Thiếu phương án'})};if(d.raw.includes('T/F'))return {ok:true,json:async()=>({valid:true,answer:'S',canonical_answer:'FALSE',route:'R1',method:'primary',seconds:.02,parsed:{question_type:'true_false',question:'Ví dụ',options:{A:'Đúng',B:'Sai'}}})};return {ok:true,json:async()=>({valid:true,answer:'A,C',canonical_answer:'A,C',route:'CALC',method:'calculation',seconds:.02,parsed:{question_type:'multi_answer',question:'Ví dụ',options:{A:'Một',B:'Hai',C:'Ba',D:'Bốn'}}})}};'''
def main():
    web=ROOT/'image_app/web';html=(web/'index.html').read_text().replace('<link rel="stylesheet" href="style.css?v=btc5">','<style>'+ (web/'style.css').read_text()+'</style>').replace('<script src="app.js?v=btc5" defer></script>','<script>'+MOCK+'\n'+(web/'app.js').read_text()+'</script>')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':800});page.set_default_timeout(5000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(html);page.wait_for_function("document.querySelector('#connection').classList.contains('ready')")
        def paste(q):page.evaluate("q=>{const dt=new DataTransfer();dt.setData('text/plain',q);document.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}",q)
        calls=lambda:page.evaluate('window.calls')
        paste(Q);paste('SHOULD NOT SEND');page.wait_for_selector('#result[data-phase=success]');assert calls()==[{'raw':Q}];assert page.locator('#answer').inner_text()=='A,C';assert page.locator('#spell').evaluate('(e)=>e.open');assert page.locator('#spellAnswer').inner_text()=='A,C';assert page.locator('.option.selected').count()==2;assert page.locator('#type').inner_text()=='Chọn nhiều đáp án';assert page.locator('#text').input_value()==Q
        paste(Q+' tiếp');page.wait_for_selector('#result[data-phase=success]');assert len(calls())==2 and calls()[-1]['raw']==Q+' tiếp'
        page.keyboard.press('Escape');page.locator('#auto').uncheck();paste(Q+' manual');assert page.locator('#result').get_attribute('data-phase')=='idle';assert len(calls())==2;page.locator('#send').click();page.wait_for_selector('#result[data-phase=success]');assert len(calls())==3
        page.keyboard.press('Escape');page.locator('#auto').check();paste('ERROR');page.wait_for_selector('#result[data-phase=error]');assert 'Thiếu phương án' in page.locator('#answerMeta').inner_text();assert page.locator('#text').input_value()=='ERROR'
        page.keyboard.press('Escape');page.locator('#new').click();assert page.locator('#text').input_value()=='';assert page.locator('#answer').inner_text()=='—'
        # Fast response: answer is committed without waiting for the visual timeline.
        page.evaluate("window.mockDelay=20;window.answerCommit=null;new MutationObserver(()=>{if(document.querySelector('#spellAnswer').textContent==='A,C'&&window.answerCommit===null)window.answerCommit=performance.now()}).observe(document.querySelector('#spellAnswer'),{childList:true,subtree:true})")
        paste(Q);page.wait_for_selector('#spell[data-phase=success]');gap=page.evaluate('window.answerCommit-window.responseAt');assert 0<=gap<100,gap
        page.wait_for_timeout(600);assert page.evaluate('frame===0')
        page.keyboard.press('Escape');page.locator('#magicEnabled').uncheck();paste(Q);page.wait_for_selector('#result[data-phase=success]');assert not page.locator('#spell').evaluate('(e)=>e.open')
        page.locator('#magicEnabled').check();page.evaluate('window.mockDelay=350');paste(Q);page.wait_for_selector('#spell[data-phase=loading]');page.keyboard.press('Escape');page.wait_for_selector('#result[data-phase=success]');assert not page.locator('#spell').evaluate('(e)=>e.open');assert page.evaluate('frame===0')
        page.emulate_media(reduced_motion='reduce');paste(Q);page.wait_for_selector('#spell[data-phase=success]');assert page.evaluate('frame===0');page.keyboard.press('Escape');page.emulate_media(reduced_motion='no-preference')
        paste('2. T/F\nCâu hỏi (đúng hay sai?): Một byte có 9 bit.');page.wait_for_selector('#spell[data-phase=success]');assert page.locator('#spellAnswer').inner_text()=='SAI';assert page.locator('#answer').inner_text()=='SAI';assert page.locator('.option.selected').inner_text()=='B\nSai';page.keyboard.press('Escape');page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors,errors
        b.close();print(f'BTC Chromium PASS: paste/auto/manual/busy/error/reset/mobile/fast/disable/Escape/reduced-motion; mock response-to-DOM {gap:.2f} ms')
if __name__=='__main__':main()
