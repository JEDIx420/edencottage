// Run with node web/check-feedback.mjs after rebuilding docs. No live test mode.
// Both hostnames exist only inside an offline Playwright context in this test.
// All responses come from disk or the fixture below. Never forward a request.
import assert from 'node:assert/strict';
import {existsSync, readFileSync, readdirSync} from 'node:fs';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium,webkit} from 'playwright';

const root=fileURLToPath(new URL('../',import.meta.url));
const viewer='https://jedix420.github.io/edencottage/';
const preview='https://preview.invalid/edencottage/';
const inbox='https://eden-cottage-inbox.netlify.app';
const relay=join(root,'feedback/public');
const headers=Object.fromEntries(readFileSync(join(relay,'_headers'),'utf8').split('\n')
  .filter(line=>line.startsWith('  ')&&line.includes(':'))
  .map(line=>[line.slice(0,line.indexOf(':')).trim(),line.slice(line.indexOf(':')+1).trim()]));
const receipt=readFileSync(join(relay,'received.html'),'utf8');
const refPattern=/^EC-[A-F0-9]{12}$/;
const message='Please check sun protection at the east door. & + /';
const reviewer='Test reviewer';
const notes=[
  {sheet:'A-101',x:.31,y:.45,text:'Ground floor door + 150 mm'},
  {sheet:'A-102',x:.64,y:.58,text:'Window sill at 900 mm. ജനൽ'}
];

async function exercise(browser,phone){
  const label=phone?'WebKit phone':'Chrome desktop';
  const context=await browser.newContext({offline:true,serviceWorkers:'block',
    viewport:phone?{width:390,height:844}:{width:1366,height:850},hasTouch:phone,isMobile:phone});
  const problems=[],posts=[],loads=[];
  let next=null;
  // Fail closed. An unexpected submission, query string, path or host is a test failure.
  await context.route('**/*',async route=>{
    const req=route.request(),url=req.url().replace(/\?v=V04(-services)?$/,''),method=req.method();
    const local=(path,contentType,headers={})=>route.fulfill({path,contentType,headers});
    if(method==='GET'){
      if(url===viewer||url===preview)return local(join(root,'docs/index.html'),'text/html; charset=utf-8');
      if(url.startsWith(viewer+'current/')&&/^current\/[A-Za-z0-9-]+\.jpg$/.test(url.slice(viewer.length))){
        return local(join(root,'docs',url.slice(viewer.length)),'image/jpeg');
      }
      if(url===inbox+'/__forms.html'||url===inbox+'/relay.js'){
        const file=url.split('/').at(-1);
        loads.push(file);
        if(!next)problems.push('Relay loaded outside explicit submission');
        return local(join(relay,file),file.endsWith('.js')?'text/javascript':'text/html',headers);
      }
    }
    if(method==='POST'&&url===inbox+'/received'&&next){
      const attempt=next;
      next=null;
      const form=Object.fromEntries(new URLSearchParams(req.postData()));
      posts.push(form);
      attempt.started(form);
      await attempt.release;
      return route.fulfill({status:attempt.status,body:attempt.body,contentType:'text/html',headers});
    }
    problems.push('Unexpected '+method+' '+url);
    return route.abort();
  });
  const page=await context.newPage();
  page.setDefaultTimeout(9000);
  page.on('pageerror',err=>problems.push(err.message));
  const field=id=>page.locator('#'+id);
  const click=id=>phone?field(id).tap():field(id).click();
  const submit=field('submitReview');
  const state=field('submissionState');
  const text=field('suggestion');
  const include=field('includePins');

  async function send({status=200,body=receipt,success=true}={}){
    const before=posts.length;
    assert(await submit.isEnabled());
    const started=Promise.withResolvers(),release=Promise.withResolvers();
    next={status,body,started:started.resolve,release:release.promise};
    let timeout;
    try{
      await click('submitReview');
      const request=await Promise.race([started.promise,new Promise((_,reject)=>{
        timeout=setTimeout(()=>reject(new Error('No intercepted form POST')),5000);
      })]);
      assert.match(request.reference,refPattern);
      assert.equal(request['form-name'],'design-review');
      assert.equal(request.website,'');
      assert.equal(request.revision,'V04');
      assert(await submit.isDisabled()&&await text.isDisabled(),'Pending form must be locked');
      await field('suggestionForm').evaluate(form=>form.requestSubmit());
      assert.equal(await page.locator('iframe').count(),1,'Second pending submission opened another frame');
    }finally{clearTimeout(timeout);release.resolve();}
    await state.waitFor();
    await page.locator('iframe').waitFor({state:'detached'});
    const payload=posts[before];
    const statusText=await state.textContent();
    assert(statusText.includes(payload.reference),'No matching receipt reference');
    assert.equal(await state.evaluate(el=>el.classList.contains('failure')),!success);
    assert.equal(await submit.isDisabled(),success);
    assert.equal(await field('submitAnother').isVisible(),success);
    if(success){
      assert.match(statusText,/submitted/i);
      await field('suggestionForm').evaluate(form=>form.requestSubmit());
      assert.equal(await page.locator('iframe').count(),0,'Second submission after confirmation');
    }else{
      assert.match(statusText,/not be confirmed/i);
      assert(await text.isEnabled());
    }
    assert.equal(posts.length,before+1);
    return payload;
  }
  async function pin(note){
    await field('sheetPicker').selectOption(note.sheet);
    await page.waitForFunction(sheet=>{
      const image=document.querySelector('#drawingImage');
      return new URL(image.src).pathname.endsWith(sheet+'.jpg')&&image.complete&&image.naturalWidth&&image.getBoundingClientRect().width;
    },note.sheet);
    await field('paperView').scrollIntoViewIfNeeded();
    const b=await field('drawingImage').boundingBox();
    const x=b.x+note.x*b.width,y=b.y+note.y*b.height;
    if(phone)await page.touchscreen.tap(x,y);else await page.mouse.click(x,y);
    await field('remark').fill(note.text);
    await click('savePin');
    await page.locator('#comments .comment').filter({hasText:note.text}).waitFor();
  }
  try{
    await page.goto(viewer+'#feedback');
    await field('feedbackPanel').waitFor();
    assert(await field('onlineOnly').isHidden());
    assert(await field('includeRow').isHidden());
    assert(await submit.isDisabled());
    await text.fill('  ');
    assert(await submit.isDisabled());
    await text.fill('  '+message+' ');
    assert.deepEqual(loads,[],'Writing a draft loaded the submission form');
    // Test a failing endpoint, a misleading 200, then an explicit confirmation.
    const failed=await send({status:503,body:'Temporarily unavailable',success:false});
    assert.equal((await text.inputValue()).trim(),message);
    const unconfirmed=await send({body:'<p>OK</p>',success:false});
    assert.equal((await text.inputValue()).trim(),message);
    const general=await send();
    assert.deepEqual(failed,general,'Retry should keep the original reference and message');
    assert.deepEqual(unconfirmed,general);
    assert.equal(general.reviewer,'Anonymous');
    assert.equal(general.suggestion,message);
    assert.equal(general.notes,'');
    assert.equal(general.sheets,'');
    await click('libraryClose');
    await click('feedback');
    assert(await submit.isDisabled()&&await field('submitAnother').isVisible());
    await click('submitAnother');
    assert.equal(await text.inputValue(),'');
    await click('pinEditor');
    for(const note of notes)await pin(note);
    await field('author').fill(reviewer);
    await click('toFeedback');
    assert(await include.isChecked()&&await field('pinSummary').isVisible());
    for(const n of notes)assert((await field('pinSummary').textContent()).includes(n.text));
    assert.equal(await field('reviewer').inputValue(),reviewer);
    assert.equal(posts.length,3,'Saving notes unexpectedly sent data');
    assert.equal(loads.length,6,'Reviewing pins loaded the relay');
    const pinned=await send();
    assert.notEqual(pinned.reference,general.reference);
    assert.equal(pinned.suggestion,'');
    assert.equal(pinned.reviewer,reviewer);
    assert.equal(pinned.sheets,'A-101, A-102');
    const links=pinned.notes.split(/\r?\n/).filter(l=>l.startsWith('https:'));
    assert.equal(links.length,notes.length);
    for(const [i,note] of notes.entries()){
      assert(pinned.notes.includes(note.text));
      const link=new URL(links[i]);
      assert.equal(link.origin+link.pathname+link.search,viewer);
      const [route,sheet,x,y]=link.hash.slice(1).split('/');
      assert.equal(route,'review');assert.equal(sheet,note.sheet);
      assert(Math.abs(+x-note.x)<.012&&Math.abs(+y-note.y)<.012,'Pin URL coordinates changed');
    }
    await click('submitAnother');
    if(!await include.isChecked())await click('includePins');
    await click('includePins');
    assert(await submit.isDisabled()&&await field('pinSummary').isHidden());
    await text.fill('Please review the gate.');
    const optedOut=await send();
    assert.equal(optedOut.notes,'');
    assert.equal(optedOut.sheets,'');
    assert.equal(optedOut.suggestion,'Please review the gate.');
    assert.notEqual(optedOut.reference,pinned.reference);
    for(const link of links){
      await page.goto(link);
      await page.locator('#markers .spot').waitFor();
      assert.equal(await field('sheetPicker').inputValue(),new URL(link).hash.split('/')[1]);
    }
    await page.reload();
    await page.locator('#markers .spot').waitFor();
    assert.equal(await page.locator('#comments .comment').count(),2,'Opting out erased saved notes');
    await page.goto(preview+'#feedback');
    await field('onlineOnly').waitFor();
    await text.fill('Local copy');
    assert(await submit.isDisabled());
    assert.equal(await page.locator('#onlineOnly a').getAttribute('href'),viewer+'#feedback');
    assert.equal(posts.length,5);
    assert.equal(loads.length,10);
    assert.deepEqual(problems,[]);
    console.log(label+' passed with 5 intercepted POSTs, including 2 simulated errors. No requests forwarded.');
  }catch(error){
    console.error(label,{problems,loads,posts:posts.length,notice:await state.allTextContents()});
    throw error;
  }finally{await context.close();}
}

// Deny outbound transport as well as setting offline mode and intercepting every request.
const settings={headless:true,proxy:{server:'http://127.0.0.1:1'}};
const chrome=await chromium.launch({...settings,channel:'chrome',args:['--enable-unsafe-swiftshader','--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND']});
try{await exercise(chrome,false);}finally{await chrome.close();}
const binary=webkit.executablePath(),cache=dirname(dirname(binary));
const installed=existsSync(binary)?binary:readdirSync(cache).filter(d=>/^webkit-\d+$/.test(d)).sort().reverse()
  .map(d=>join(cache,d,'pw_run.sh')).find(p=>existsSync(p));
assert(installed,'Install the Playwright WebKit browser before running phone checks.');
const browser=await webkit.launch({...settings,executablePath:installed});
try{await exercise(browser,true);}finally{await browser.close();}
