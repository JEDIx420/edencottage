// Check the public V05 proposal against the accepted V04 viewer.
import {chromium} from 'playwright';
import {strict as assert} from 'node:assert';
import {mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const files=fileURLToPath(new URL('./checks/',import.meta.url));
mkdirSync(files,{recursive:true});
const base=process.argv[2]||'http://127.0.0.1:8341/';
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try{
  const page=await browser.newPage({viewport:{width:390,height:844},hasTouch:true,reducedMotion:'reduce'});
  const shot=name=>page.screenshot({path:files+'air-'+name+'.png'});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'#changes');
  await page.waitForSelector('#cover',{state:'hidden'});
  assert.match(await page.textContent('#revisionCount'),/6 pending · 36 accepted/);
  await page.tap('#revisions summary');
  await shot('changes');
  const url=await page.locator('#revisionList a[href*="airflow/"]').evaluate(a=>a.href);
  assert.equal(url,new URL('airflow/',base).href);
  await page.goto(url);
  assert.match(await page.innerText('main'),/V05 proposal\s+\/\s+V04 remains current/i);
  assert.match(await page.innerText('.summary'),/96.5%/);
  const names=await page.locator('#room option').evaluateAll(list=>list.map(el=>el.value));
  assert.equal(names.length,8);
  for(const id of names){
    await page.selectOption('#room',id);
    assert.equal(await page.getAttribute('.chosen[data-route]','data-route'),id);
    assert.equal(await page.getAttribute('#tour','href'),'../#changes/vincy/walk/'+id);
  }
  for(const width of [320,390,1024]){
    await page.setViewportSize({width,height:820});
    for(const floor of ['ground','first']){
      await page.tap('#'+floor);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      const before=await page.innerText('#route');
      await page.tap('#reverse');
      assert.notEqual(await page.innerText('#route'),before);
      await shot(floor+width);
    }
  }
  await page.click('#tour');
  await page.waitForSelector('#cover',{state:'hidden'});
  for(const [id,name] of [['master-storage','Master storage'],['bedroom-1','Bedroom 1'],['bedroom-3','Bedroom 3']]){
    await page.goto(base+'#changes/vincy/walk/'+id);
    await page.waitForFunction(n=>document.querySelector('#where').textContent===n,name);
    assert.equal(await page.getAttribute('[data-version=vincy]','aria-pressed'),'true');
    await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
    await shot(id);
  }
  await page.tap('#endCompare');
  assert.match(await page.textContent('#brand p'),/Concept V04/);
  assert.deepEqual(errors,[]);
  console.log('V04 restored. Verified V05 menu, eight rooms, two floors, reversible arrows and bedroom tours.');
}finally{await browser.close();}
