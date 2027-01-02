// Usage: node web/lines-check.mjs [https://jedix420.github.io/edencottage/lines/]
import assert from 'node:assert/strict';
import {chromium, webkit} from 'playwright';
import {fileURLToPath} from 'node:url';
import {mkdirSync, readFileSync, readdirSync, existsSync} from 'node:fs';
import {dirname, join} from 'node:path';

const base=process.argv[2]||new URL('../docs/lines/index.html',import.meta.url).href;
const out=fileURLToPath(new URL('../tmp/house/line-tests/',import.meta.url));
mkdirSync(out,{recursive:true});
const views=['site','ground','first','roof','north','east','south','west','section','entry','gates'];

async function check(browser,name,phone){
  const page=await browser.newPage({viewport:phone?{width:390,height:844}:{width:1350,height:860},
    isMobile:phone,hasTouch:phone,acceptDownloads:true});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const click=selector=>phone?page.tap(selector):page.click(selector);
  const screenshot=label=>page.screenshot({path:out+name+'-'+label+'.png'});
  const goto=async id=>{
    await page.goto(base+'#'+id);
    await page.waitForFunction(key=>document.querySelector('#list').value===key,id);
    await page.evaluate(()=>document.fonts.ready);
  };
  const position=([x,y])=>page.locator('#paper').evaluate((e,[x,y])=>{
    const p=new DOMPoint(x,y).matrixTransform(e.getScreenCTM());
    return {x:p.x,y:p.y};
  },[x,y]);
  async function select([x,y]){
    const p=await position([x,y]);
    if(phone)await page.touchscreen.tap(p.x,p.y);
    else await page.mouse.click(p.x,p.y);
  }
  const zoom=async()=>parseInt(await page.textContent('#zoom'));
  await goto('ground');
  assert.equal(await page.locator('#files a[href*="Coordination-V04.pdf"]').count(),1);
  assert.equal(await page.locator('#files a[href*="Engineering-V04.zip"]').count(),1);
  for(const id of views){
    if(phone)await page.selectOption('#list',{value:id});
    else await click('#index a[href="#'+id+'"]');
    await page.waitForFunction(id=>document.querySelector('a[aria-current]').hash==='#'+id,id);
    assert.equal(await zoom(),100);
    assert.match(await page.title(),/Eden Cottage V04/);
    assert((await page.locator('#paper path').count())>10,id);
    const bbox=await page.locator('#paper').evaluate(el=>{
      const r=el.getBoundingClientRect(),b=el.getBBox(),m=el.getScreenCTM();
      return [b.x*m.a+m.e-r.left,b.y*m.d+m.f-r.top,r.right-((b.x+b.width)*m.a+m.e),r.bottom-((b.y+b.height)*m.d+m.f)];
    });
    assert(bbox.every(v=>v>=-1),id+' clipped '+bbox.join(' '));
    await screenshot(id);
    assert.match(await page.getAttribute('#pdf','href'),/^\.\.\/current\/[AS]-\d+\.pdf\?v=V04-services$/);
    assert.match(await page.getAttribute('#cad','href'),/\.dxf\?v=V04-services$/);
    if(id==='site')assert.match(await page.textContent('#paper'),/ST-01/);
    if(id==='ground')assert.match(await page.textContent('#paper'),/5390/);
    if(id==='first')assert.equal((await page.textContent('#paper')).match(/FIXED GUARD/g)?.length,2);
  }
  await goto('ground');
  await click('#layers');
  for(const key of ['dimensions','labels','furniture']){
    const layer=page.locator('#paper g.'+key).first(),before=await layer.isVisible();
    await click('#'+key);
    assert.equal(await layer.isVisible(),!before,key+' visibility');
    await click('#'+key);
  }
  await click('#layers');
  await click('#in');
  assert.equal(await zoom(),135);
  await click('#fit');
  await click('#measure');
  await select([55,68]);await select([55+11800/75,68]);
  assert.equal((await page.textContent('#reading')).replace(/[,\s]/g,''),'≈11800mm');
  assert.match(await page.getAttribute('#review','href'),/A-101\/0.130952\/0.228956/);
  await screenshot('distance');
  await click('#clear');
  assert.equal(await page.textContent('#reading'),'Tap first point');
  await goto('site');
  await select([64+3.4*5,76-3.1*5]);await select([64+6.2*5,76-3.1*5]);
  assert.equal((await page.textContent('#reading')).replace(/[,\s]/g,''),'≈2800mm');
  await click('#end');await click('#focus');
  assert(!(await page.isVisible('header')));
  await click('#focus');
  await goto('ground');
  await click('#downloads');
  assert(await page.isVisible('#files'));
  if(!phone){
    const [download]=await Promise.all([page.waitForEvent('download'),click('#vector')]);
    const svg=readFileSync(await download.path(),'utf8');
    assert(!svg.includes('class="furniture"'));
    assert.match(svg,/width="420mm"/);
    assert.match(svg,/1:75 at A3/);
    assert.match(svg,/Eden Cottage  \/  V04/);
    assert.equal(await page.evaluate(text=>new DOMParser().parseFromString(text,'image/svg+xml').querySelectorAll('parsererror').length,svg),0);
    await page.mouse.move(785,400);await page.mouse.wheel(0,-170);
    await page.waitForFunction(()=>document.querySelector('#zoom').textContent!=='100%');
    await page.keyboard.press('0');
    assert.equal(await zoom(),100);
    const v=await page.getAttribute('#paper','viewBox');
    await page.mouse.down();await page.mouse.move(900,300,{steps:8});await page.mouse.up();
    assert.notEqual(await page.getAttribute('#paper','viewBox'),v);
    await page.keyboard.press('0');
  }else{
    await click('#downloads');
    for(const [width,height] of [[320,568],[360,780],[844,390],[1024,768],[390,844]]){
      await page.setViewportSize({width,height});await page.waitForTimeout(70);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow at '+width);
      for(const id of ['fit','downloads','measure','layers','focus']){
        assert(await page.locator('#'+id).evaluate(el=>{
          const r=el.getBoundingClientRect();
          return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
        }),id+' unreachable at '+width);
      }
    }
  }
  assert.deepEqual(errors,[]);
  console.log(name+': all 11 drawings fit, ST-01, 11.8 m and 2.8 m calibrations, layers, review links and controls passed.');
  await page.close();
}

async function pinch(browser){
  const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  await page.goto(base+'#ground');
  const cdp=await page.context().newCDPSession(page);
  const touch=(type,xs)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:xs.map((x,id)=>({x,y:415,id}))});
  const zoom=async()=>parseInt(await page.textContent('#zoom'));
  await touch('touchStart',[155,235]);
  for(const pair of [[135,255],[115,275],[95,295]])await touch('touchMove',pair);
  await touch('touchEnd',[]);
  assert.equal(await zoom(),250);
  await page.tap('#fit');
  await touch('touchStart',[194,196]);
  for(const pair of [[195,195],[193,197],[182,208],[177,213]])await touch('touchMove',pair);
  await touch('touchEnd',[]);
  assert((await zoom())<200);
  await page.tap('#fit');
  await touch('touchStart',[95,295]);
  for(const pair of [[150,240],[190,200],[200,190],[260,130],[295,95]])await touch('touchMove',pair);
  await touch('touchEnd',[]);
  assert((await zoom())<=100);
  await page.tap('#fit');
  await page.touchscreen.tap(190,407);await page.touchscreen.tap(190,407);
  assert.equal(await zoom(),100);
  assert.equal(await page.evaluate(()=>window.visualViewport.scale),1);
  await page.close();
  console.log('Touch pinch, near-zero finger spacing, fit and accidental double tap passed.');
}

const chrome=await chromium.launch({channel:'chrome'});
try{await check(chrome,'desktop',false);await pinch(chrome);}finally{await chrome.close();}
const binary=webkit.executablePath(),cache=dirname(dirname(binary));
const executablePath=existsSync(binary)?binary:readdirSync(cache).filter(d=>/^webkit-\d+$/.test(d)).sort().reverse()
  .map(d=>join(cache,d,'pw_run.sh')).find(existsSync);
const safari=await webkit.launch({executablePath});
try{await check(safari,'mobile',true);}finally{await safari.close();}
