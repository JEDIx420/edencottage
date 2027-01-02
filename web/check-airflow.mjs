// Check the public ventilation study against its working and accepted scenes.
import {chromium} from 'playwright';
import {strict as assert} from 'node:assert';
import {mkdirSync,readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const read=path=>JSON.parse(readFileSync(new URL('../vincy/'+path,import.meta.url)));
const scene=read('scene.json'),accepted=read('accepted/scene.json');
const changes=read('changes.json'),approved=read('accepted/changes.json');
const pending=changes.filter(c=>!approved.some(a=>a.title===c.title&&a.view===c.view&&a.detail===c.detail));
const {run,depth,height,west}=scene.ventilation;
const passage=west.filter(w=>w.level).reduce((v,w)=>v+(w.end-w.start)*(w.head-w.sill)*depth,0);
const original=accepted.objects.filter(o=>o.name==='Wardrobe').reduce((v,o)=>v+o.size[0]*o.size[1]*o.size[2],0);
const remaining=run*depth*height-passage;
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
  assert.equal(await page.textContent('#revisionCount'),pending.length+' pending · '+approved.length+' accepted');
  await page.tap('#revisions summary');
  assert((await page.textContent('#revisionList')).includes(scene.revision));
  await shot('changes');
  const url=await page.locator('#revisionList a[href*="airflow/"]').evaluate(a=>a.href);
  assert.equal(url,new URL('airflow/',base).href);
  await page.goto(url);
  assert.equal((await page.textContent('.eyebrow')).replace(/\s+/g,' '),scene.revision+' proposal / '+accepted.revision+' remains current');
  const summary=await page.textContent('.summary');
  for(const value of [(Math.abs(remaining-original)*100/original).toFixed(1)+'%',remaining.toFixed(2)+' m³',
    original.toFixed(2)+' m³',passage.toFixed(2)+' m³',run.toFixed(2)+' m'])assert(summary.includes(value),value);
  assert(summary.includes(remaining>original?'more':'less'));
  assert.equal(await page.locator('.pair').count(),16);
  const centres=await page.locator('.pair').evaluateAll(lines=>lines.map(el=>[
    +el.closest('[data-level]').dataset.level,
    (el.x1.baseVal.value+el.x2.baseVal.value)/80,
    (el.y1.baseVal.value+el.y2.baseVal.value)/80
  ]));
  const opening=(l,x,y)=>centres.some(([a,b,c])=>a===l&&Math.hypot(x-b,y-c)<.001);
  for(const {level,center:[x,y]} of scene.objects.filter(o=>o.name==='Vent rail'))
    assert(opening(level,x,y),'Missing opening upper pane at '+[level,x,y]);
  for(const w of west)assert(opening(w.level,.1,(w.start+w.end)/2),'Missing west opening for '+w.name);
  const names=await page.locator('#room option').evaluateAll(list=>list.map(el=>el.value));
  assert.equal(names.length,8);
  for(const id of names){
    await page.selectOption('#room',id);
    assert.equal(new URL(page.url()).hash,'#'+id);
    assert.equal(await page.getAttribute('.chosen[data-route]','data-route'),id);
    assert.equal(await page.getAttribute('#tour','href'),'../#changes/vincy/walk/'+id);
    const floor=await page.getAttribute('#first','aria-pressed')==='true'?'first':'ground';
    assert.equal(await page.getAttribute('#compare','href'),'../#changes/'+floor);
    const [start,end]=await page.locator('.chosen[data-route] path:not(.reverse)').evaluate(node=>{
      const svg=node.ownerSVGElement.viewBox.baseVal;
      return [0,node.getTotalLength()].map(d=>{
        const p=node.getPointAtLength(d);
        return p.x>=svg.x&&p.x<=svg.x+svg.width&&p.y>=svg.y&&p.y<=svg.y+svg.height;
      });
    });
    assert(start&&end,id+' airflow clipped');
  }
  await page.reload();
  assert.equal(await page.inputValue('#room'),names.at(-1));
  await page.tap('[data-id="bedroom-3"] text');
  assert.equal(await page.inputValue('#room'),'bedroom-3');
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
  assert((await page.textContent('#brand p')).includes('Concept '+accepted.revision));
  assert.deepEqual(errors,[]);
  console.log(accepted.revision+' restored. Verified '+scene.revision+' menu, volumes, eight rooms, two floors, reversible arrows and bedroom tours.');
}finally{await browser.close();}
