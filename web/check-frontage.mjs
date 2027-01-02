// Check the published comparison, room links, approach and service layer scope.
import {chromium,webkit} from 'playwright';
import assert from 'node:assert/strict';
import {readFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {walkSlug} from './navigation.js';
const read=name=>JSON.parse(readFileSync(new URL('../vincy/'+name+'scene.json',import.meta.url)));
const current=read('accepted/'),work=read('');
const base=process.argv.find(a=>/^https?:/.test(a))||'http://127.0.0.1:8341/';
const files=fileURLToPath(new URL('./checks/',import.meta.url));
mkdirSync(files,{recursive:true});
const safari=process.argv.includes('--webkit');
const br=safari?await webkit.launch({executablePath:process.env.WEBKIT_EXECUTABLE||webkit.executablePath()}):
  await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try{
  const page=await br.newPage({viewport:{width:390,height:844},reducedMotion:'reduce',hasTouch:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const ready=()=>page.waitForSelector('#cover',{state:'hidden',timeout:15000});
  const tap=s=>page.tap(s,{timeout:5000});
  const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
  await page.goto(base+'#changes/ground');
  await ready();
  await tap('#revisions summary');
  const link=await page.locator('#revisionList a[href*="frontage/"]').evaluate(a=>a.href);
  assert.equal(link,new URL('frontage/',base).href);
  await page.goto(link);
  const metres=await page.locator('#distances td span').allTextContents();
  for(const [i,s] of [current,work].entries()){
    const edge=(name,sign)=>s.objects.filter(o=>o.name===name&&o.level<=0).map(o=>o.center[0]+sign*o.size[0]/2);
    const approach=Math.min(...edge('Pedestrian gate',-1))-Math.max(...edge('Porch tread',1));
    assert.equal(metres[i],(s.plot[1][0]-s.width).toFixed(2)+' m');
    assert.equal(metres[i+2],approach.toFixed(2)+' m');
  }
  const links=await page.locator('#schedule a').evaluateAll(list=>list.map(a=>new URL(a.href).hash));
  assert.equal(links.length,work.rooms.length);
  for(const hash of links)assert(work.views.some(v=>hash==='#changes/vincy/'+walkSlug(v.name)),hash);
  await tap('#outline');assert.equal(await page.locator('body.compare').count(),0);
  await tap('#outline');
  for(const width of [320,390,1200]){
    await page.setViewportSize({width,height:820});
    for(const [i,model] of [current,work].entries()){
      await tap('#switch button:nth-child('+(i+1)+')');
      assert.equal(await page.locator('[data-plan="'+model.revision+'"]:visible').count(),2);
      assert.equal(await page.getAttribute('#walk','href'),'../#changes/'+(i?'vincy':'current')+'/walk/front-door');
      assert(await fits());
    }
    await page.screenshot({path:files+'frontage-'+width+'.png'});
  }
  await page.setViewportSize({width:390,height:844});
  for(const name of await page.locator('#group button').allTextContents()){
    await tap('#group button:text-is("'+name+'")');
    assert.equal(await page.getAttribute('#schedule tbody:visible','data-section'),name);
    for(const unit of ['m²','sq ft']){
      await tap('#units button:text-is("'+unit+'")');
      assert.equal(await page.innerText('#areaLabel'),name+' · '+unit);
      assert(await fits());
    }
  }
  await tap('#walk');await ready();
  await page.waitForFunction(()=>document.querySelector('#where').textContent==='Front door');
  assert.equal(await page.getAttribute('[data-version=vincy]','aria-pressed'),'true');
  await tap('#xray');
  for(const version of ['vincy','current','split']){
    await tap('[data-version='+version+']');
    for(const id of ['serviceMode','septicFocus'])assert.equal(await page.isDisabled('#'+id),version!=='current');
  }
  await tap('#endCompare');
  assert((await page.textContent('#brand p')).includes('Concept '+current.revision));
  assert(await page.isEnabled('#serviceMode'));
  assert.deepEqual(errors,[]);
  console.log('Verified both frontage drawings and measurements, '+links.length+' room links, mobile controls and '+current.revision+' service isolation.');
}finally{await br.close();}
