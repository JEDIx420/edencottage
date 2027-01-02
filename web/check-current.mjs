// Self-contained visual and interaction regression checks on the local or deployed viewer.
import {chromium} from 'playwright';
import {mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const shots=fileURLToPath(new URL('../tmp/house/current/',import.meta.url));
mkdirSync(shots,{recursive:true});
const br=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
const page=await br.newPage({viewport:{width:1200,height:810}});
const errors=[];
page.on('pageerror',e=>errors.push(e.message));
const base=process.argv[2]||new URL('../docs/index.html',import.meta.url).href;
try{
  await page.goto(base+'#walk/master-bedroom');
  await page.locator('#cover').waitFor({state:'hidden'});
  assert.match(await page.textContent('#brand p'),/Concept V03/);
  assert.equal(await page.textContent('#where'),'Master bedroom');
  await page.setViewportSize({width:390,height:844});
  await page.click('#curtains');await page.click('#changes');
  assert.match(await page.textContent('#revisionCount'),/accepted/);
  await page.click('[data-version="vincy"]');
  await page.click('#endCompare');
  assert.equal(await page.textContent('#where'),'Master bedroom');
  await page.click('#curtains');
  await page.goto(base+'#walk/north-courtyard');
  await page.waitForTimeout(850);await page.screenshot({path:shots+'court-mobile.png'});
  await page.setViewportSize({width:1200,height:810});
  for (const view of ['xray','offsets','walk/chicken-run','walk/pond-court','walk/dining','walk/music-nook',
                      'walk/orchard-view','walk/bedroom-3','walk/office-theatre','walk/sky-lounge','walk/master-bedroom','walk/north-courtyard','walk/vehicle-gate','walk/cinema','walk/kitchen-storage']){
    await page.goto(base+'#'+view);
    await page.waitForTimeout(1100);
    const key=shots+view.split('/').pop();
    const a=await page.screenshot({path:key+'.png'});
    if(view==='xray'){
      assert.equal(await page.getAttribute('#xray','aria-pressed'),'true');
      await page.click('[data-layer=wall]'); await page.waitForTimeout(400);
      assert(!a.equals(await page.screenshot()),'xray layer not changed');
      await page.click('#reset');await page.waitForTimeout(500);
      assert.equal(await page.getAttribute('[data-layer=wall]','aria-pressed'),'true');
    }else if(view==='offsets'){
      assert.equal(await page.getAttribute('[data-layer=offset]','aria-pressed'),'true');
      await page.setViewportSize({width:390,height:844});await page.waitForTimeout(800);
      await page.screenshot({path:key+'-phone.png'});
      for(const id of ['downloads','feedback','layersToggle']){
        assert(await page.locator('#'+id).evaluate(e=>{
          const r=e.getBoundingClientRect();
          return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
        }),'Unreachable control '+id);
      }
      await page.click('#layersToggle');assert(!await page.isVisible('#switches'));
      await page.click('#layersToggle');assert(await page.isVisible('#switches'));
      await page.setViewportSize({width:1200,height:810});
    }else{
      const slug=(await page.textContent('#where')).toLowerCase().replace(/[^a-z0-9]+/g,'-');
      assert.equal('walk/'+slug,view);
    }
    if(view==='walk/chicken-run'){
      await page.waitForTimeout(1250); assert(!a.equals(await page.screenshot()),'Flock static');
    }
    console.log(view);
  }
  assert.deepEqual(errors,[]);
}finally{await br.close()}
