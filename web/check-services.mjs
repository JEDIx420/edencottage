import {chromium,webkit} from 'playwright';
import assert from 'node:assert/strict';
import {dirname,join} from 'node:path';
import {readFileSync,readdirSync,existsSync} from 'node:fs';
const base=new URL(process.argv[2]||'http://127.0.0.1:8341/');
const data=JSON.parse(readFileSync(new URL('../output/house/services.json',import.meta.url)));
const binary=webkit.executablePath(),cache=dirname(dirname(binary));
const executablePath=existsSync(binary)?binary:readdirSync(cache).filter(d=>/^webkit-\d+$/.test(d)).sort().reverse()
  .map(d=>join(cache,d,'pw_run.sh')).find(existsSync);
for(const engine of [chromium,webkit]){
  const b=await engine.launch(engine===chromium?{channel:'chrome',args:['--enable-unsafe-swiftshader']}:{executablePath});
  const page=await b.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},reducedMotion:'reduce'});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,180))});
  const go=async slug=>{
    const url=new URL(slug,base);url.search=base.search;
    await page.goto(url.href);
  };
  const tap=sel=>page.locator(sel).tap();
  const ready=async()=>await page.locator('#cover').waitFor({state:'hidden'});
  const settle=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const canvas=async()=>{await settle();return page.screenshot({clip:{x:12,y:425,width:362,height:265}})};
  const doubleTap=async(x,y)=>{
    const coord=()=>page.evaluate(()=>[visualViewport.scale,innerWidth]);
    const before=await coord();
    await page.touchscreen.tap(x,y);await page.touchscreen.tap(x,y);await page.waitForTimeout(380);
    assert.deepEqual(await coord(),before,'Double tap changed the viewport '+page.url());
  };
  const on=async id=>await page.getAttribute('#networks [data-layer='+id+']','aria-pressed')==='true';
  try{
    await go('#xray');await ready();
    const original=await canvas();await doubleTap(172,537);assert(original.equals(await canvas()),'X-ray zoom jumped');
    await tap('#serviceMode');assert(await on('power'));
    await tap('#allSystems');
    for(const s of data.systems)assert(await on(s.id));
    await tap('#allSystems');
    const blank=await canvas(),shots=[];
    for(const s of data.systems){
      const sel='#networks [data-layer='+s.id+']';
      await tap(sel);assert(await on(s.id));
      const actual=await canvas();
      assert(!actual.equals(blank)&&shots.every(p=>!p.equals(actual)),s.id+' must have visible geometry');
      shots.push(actual);await tap(sel);assert(!await on(s.id));
    }
    await tap('#networks [data-layer=cold]');await tap('#networks [data-layer=hot]');await tap('#onlySystem');
    assert(!await on('cold')&&await on('hot'));
    await tap('#septicFocus');assert(await on('waste'));assert.match(await page.innerText('#routeNote'),/1.51 m/);
    const septic=await canvas();await tap('#networks [data-layer=septic]');assert(!septic.equals(await canvas()));
    await tap('#networks [data-layer=septic]');
    await tap('#layersToggle');await tap('#layersToggle');
    await tap('#layerFit');await tap('[data-level="1"]');await tap('[data-level="2"]');await tap('[data-level="-1"]');
    await tap('#buildingMode');await tap('#reset');await doubleTap(198,501);
    for(const width of [320,390,760]){
      await page.setViewportSize({width,height:780});
      for(const id of ['plans','reset','xray','walk','orbit','rooms']){
        assert(await page.locator('#'+id).evaluate(el=>{
          const r=el.getBoundingClientRect();
          return r.left>=0&&r.right<=innerWidth&&el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
        }),'Covered '+id+' at '+width);
      }
    }
    await page.setViewportSize({width:390,height:844});
    if(engine===chromium){
      await tap('#reset');await tap('#xray');await tap('#layersToggle');
      const cdp=await page.context().newCDPSession(page);
      const send=(type,ds)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:ds.map((x,i)=>({x,y:490,id:i+1}))});
      await settle();const a=await canvas();
      await send('touchStart',[170,220]);
      for(let d=0;d<=48;d+=6)await send('touchMove',[170-d,220+d]);
      await send('touchEnd',[]);assert(!a.equals(await canvas()),'Native 3D pinch zoom unavailable');
      await tap('#layersToggle');await tap('#layerFit');await tap('#layersToggle');assert(a.equals(await canvas()),'Fit did not restore framing');
    }
    await tap('#reset');
    await page.locator('#stage canvas').dispatchEvent('wheel',{deltaY:123});await settle();
    await tap('#recover');assert(await page.locator('#recover').isHidden());
    await tap('#plans');await page.waitForURL('**/lines/');await doubleTap(250,395);
    for(const slug of ['current/','current/checks.html','studies/','r03.html']){
      await go(slug);if(slug==='r03.html')await ready();
      await doubleTap(183,375);
      if(slug==='current/checks.html'){
        await tap('#show3');assert.match(await page.innerText('#reading'),/1.818 m/);
        await tap('#show4');assert.match(await page.innerText('#reading'),/3.068 m/);
      }
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'Overflow '+slug);
    }
    assert.deepEqual(errors,[]);
    console.log(engine.name(),'6 services, septic, route isolation, mobile controls and double taps passed.');
  }finally{await b.close()}
}
