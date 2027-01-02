// Run after npm --prefix web run build. Both the tour and the edited
// comparison fixture run offline. The fixture never touches the real export.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {cpSync,mkdirSync,mkdtempSync,readFileSync,rmSync,symlinkSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,basename} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {chromium,webkit} from 'playwright';
import {navigation} from './navigation.js';

const root=fileURLToPath(new URL('../',import.meta.url));
const shots=join(root,'web/checks');
mkdirSync(shots,{recursive:true});
const read=file=>readFileSync(join(root,file));
assert(read('docs/index.html').equals(read('output/house/index.html')));
const changes=JSON.parse(read('vincy/changes.json'));
const roomAreas=file=>navigation(JSON.parse(read(file))).places
  .filter(p=>p.room).sort((a,b)=>a.level-b.level)
  .map(p=>[p.name,(p.room.area*10.76391041671).toFixed(1)+' sq ft']);
const issued=roomAreas('vincy/accepted/scene.json'),proposed=roomAreas('vincy/scene.json');
const temp=mkdtempSync(join(tmpdir(),'eden-comparison-'));
const safari=process.argv.includes('--webkit');
const browser=safari?await webkit.launch({executablePath:process.env.WEBKIT_EXECUTABLE||webkit.executablePath()}):
  await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try{
  const page=await browser.newPage({viewport:{width:1160,height:755},reducedMotion:'reduce',offline:true,hasTouch:true});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  page.on('request',req=>{if(!/^(file|data):/.test(req.url()))errors.push(req.url());});
  const loc=id=>page.locator('#'+id);
  const shot=name=>page.screenshot({path:join(shots,name+(safari?'-webkit':'')+'.png')});
  const pressed=selector=>page.getAttribute(selector,'aria-pressed');
  const verifyAreas=async(expectedAreas=proposed)=>{
    const areas=await page.locator('#placeList button span').evaluateAll(labels=>
      labels.map(el=>[el.parentElement.firstChild.textContent,el.textContent]));
    assert.deepEqual(areas,expectedAreas);
  };
  const reachable=async selector=>assert(await page.locator(selector).evaluate(el=>{
    const r=el.getBoundingClientRect();
    return r.width>0&&r.left>=0&&r.right<=innerWidth&&el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
  }),selector+' is obscured at '+page.viewportSize().width);
  const url=pathToFileURL(join(root,'docs/index.html')).href;
  await page.goto(url);
  await loc('cover').waitFor({state:'hidden',timeout:15000});
  assert(await loc('compareTools').isHidden());
  assert.match(await page.textContent('#brand p'),/Concept V04/);
  await reachable('#changes');
  await shot('changes-entry');
  await loc('rooms').click();
  await verifyAreas(issued);
  await page.keyboard.press('Escape');
  await loc('changes').click();
  assert.equal(await pressed('[data-version="split"]'),'true');
  assert.equal(await loc('sameDesign').isVisible(),!changes.length);
  const approved=JSON.parse(read('vincy/accepted/changes.json'));
  const pending=changes.filter(c=>!approved.some(a=>JSON.stringify(a)===JSON.stringify(c)));
  assert.equal(await loc('revisionList').locator('button').count(),approved.length+pending.length);
  if(!pending.length)assert.match(await loc('revisionCount').textContent(),/Up to date/);
  await shot('changes-split');
  const grip=await page.locator('#divider span').boundingBox();
  await page.mouse.move(grip.x+grip.width/2,grip.y+grip.height/2);
  await page.mouse.down();await page.mouse.move(800,375,{steps:3});await page.mouse.up();
  const pos=Number(await loc('split').inputValue());
  assert(pos>65&&pos<72,'The divider should follow the drag');
  await loc('split').press('ArrowLeft');
  assert.equal(Number(await loc('split').inputValue()),pos-1);
  for(const mode of ['current','vincy','split']){
    await page.click('[data-version="'+mode+'"]');
    assert.equal(await loc('divider').isVisible(),mode==='split');
  }
  await page.click('[data-level="1"]');
  await loc('xray').click();
  await page.click('[data-layer="wall"]');
  for(const [width,height] of [[390,844],[320,640],[667,375],[768,900],[960,780]]){
    await page.setViewportSize({width,height});
    for(const s of ['#endCompare','[data-version="current"]','[data-version="vincy"]','#layersToggle'])await reachable(s);
    if(width===390)await shot('changes-xray-phone');
    await loc('endCompare').click();
    for(const id of ['downloads','changes','feedback','tour','help'])await reachable('#'+id);
    assert.equal(await pressed('[data-level="1"]'),'true');
    assert.equal(await pressed('[data-layer="wall"]'),'false');
    await loc('changes').click();
  }
  await page.setViewportSize({width:390,height:844});
  await page.goto(url+'#changes/rooms');
  await loc('places').waitFor();
  await reachable('#places [data-close]');
  await verifyAreas();
  await shot('sqft-phone');
  await page.keyboard.press('Escape');
  assert(await loc('places').isHidden());
  assert.notEqual(new URL(page.url()).hash,'#changes/rooms');
  await page.goto(url+'#changes/walk/kitchen');
  await page.waitForFunction(()=>document.getElementById('where').textContent==='Kitchen');
  assert.equal(await pressed('#walk'),'true');
  await shot('changes-room-phone');
  await loc('rooms').click();
  await page.locator('#placeList button').filter({hasText:'Bedroom 3'}).click();
  await page.waitForFunction(()=>document.getElementById('where').textContent==='Bedroom 3');
  assert.equal(new URL(page.url()).hash,'#changes/walk/bedroom-3');
  await page.keyboard.press('Escape');
  assert.equal(new URL(page.url()).hash,'#walk/bedroom-3');
  assert(!await loc('compareTools').isVisible());
  assert.equal(await loc('where').textContent(),'Bedroom 3');
  await loc('reset').click();
  await shot('changes-entry-phone');
  for(const id of ['downloads','changes','feedback'])await reachable('#'+id);
  await loc('changes').tap();
  await page.locator('#revisions summary').tap();
  await loc('revisionList').getByRole('button',{name:/Room areas in square feet/}).tap();
  await loc('places').waitFor();
  assert.equal(new URL(page.url()).hash,'#changes/current/rooms');
  await page.locator('[data-version="vincy"]').tap();
  assert.equal(await pressed('[data-version="vincy"]'),'true');
  await verifyAreas();
  await loc('endCompare').tap();
  assert(await loc('compareTools').isHidden());
  assert(await loc('places').isHidden());
  await page.goto(url+'#changes/vincy/first');
  await page.locator('#tags button').filter({hasText:'Master bedroom'}).waitFor({state:'visible'});
  await shot('vincy-first-phone');
  await loc('rooms').tap();
  await page.locator('#placeList button').filter({hasText:'Master bedroom'}).tap();
  assert.equal(new URL(page.url()).hash,'#changes/vincy/walk/master-bedroom');
  await page.waitForFunction(()=>document.getElementById('where').textContent==='Master bedroom');
  await shot('vincy-master-phone');
  await reachable('#curtains');
  await loc('curtains').tap();
  assert.equal(await loc('curtains').textContent(),'Open curtains');
  await shot('vincy-blackout-phone');
  await loc('curtains').tap();
  assert.equal(await loc('curtains').textContent(),'Close curtains');
  await page.locator('[data-version="current"]').tap();
  assert.equal(new URL(page.url()).hash,'#changes/current/walk/master-bedroom');
  await reachable('#curtains');
  await page.locator('[data-version="split"]').tap();
  assert.equal(new URL(page.url()).hash,'#changes/walk/master-bedroom');
  await loc('rooms').tap();
  await page.locator('[data-version="current"]').tap();
  await verifyAreas(issued);
  await page.locator('[data-version="vincy"]').tap();
  await verifyAreas();
  await loc('endCompare').tap();
  assert.equal(new URL(page.url()).hash,'#walk/master-bedroom');
  await page.goto(url+'#changes/vincy/walk/vehicle-gate');
  await loc('gatePreview').waitFor({state:'visible'});
  await reachable('#gatePreview');
  assert(await loc('curtains').isHidden());
  const gateImage=()=>page.screenshot({clip:{x:50,y:254,width:280,height:296}});
  const closedGate=await gateImage();
  await loc('gatePreview').tap();
  await page.waitForFunction(()=>document.getElementById('gatePreview').textContent==='Close gate');
  await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
  assert(!closedGate.equals(await gateImage()),'Gate did not slide open');
  await loc('gatePreview').tap();
  await page.goto(url+'#changes/vincy/walk/office-theatre');
  await loc('gatePreview').waitFor({state:'hidden'});
  await reachable('#curtains');
  await loc('endCompare').tap();
  console.log('Checked '+issued.length+' current and '+proposed.length+' Vincy room areas and matched room switching.');
  console.log('Desktop and phone controls, divider, deep links, layers and room continuity passed.');

  // Tint both sides of the facade in a temporary proposal. Verify actual
  // rendered pixels against the two single-view renders, away from controls.
  const source=join(temp,'web');
  cpSync(join(root,'web'),source,{recursive:true,filter:p=>!['node_modules','checks'].includes(basename(p))});
  symlinkSync(join(root,'web/node_modules'),join(source,'node_modules'),'dir');
  cpSync(join(root,'vincy'),join(temp,'vincy'),{recursive:true});
  mkdirSync(join(temp,'docs'),{recursive:true});
  mkdirSync(join(temp,'docs/current'));
  mkdirSync(join(temp,'output/house'),{recursive:true});
  writeFileSync(join(temp,'output/house/scene.json'),read('vincy/accepted/scene.json'));
  writeFileSync(join(temp,'output/house/services.json'),read('output/house/services.json'));
  const fixture=JSON.parse(read('vincy/accepted/scene.json'));
  for(const name of Object.keys(fixture.materials))fixture.materials[name]='#ab1842';
  fixture.materials.wall='#ab1842';
  writeFileSync(join(temp,'vincy/scene.json'),JSON.stringify(fixture));
  writeFileSync(join(temp,'vincy/offsets.json'),read('vincy/accepted/offsets.json'));
  writeFileSync(join(temp,'vincy/changes.json'),JSON.stringify([
    {title:'Test finish',detail:'Temporary colour for regression testing',view:'exterior'}
  ]));
  execFileSync(process.execPath,['build.mjs'],{cwd:source});
  await page.setViewportSize({width:800,height:540});
  const fixtureUrl=pathToFileURL(join(temp,'docs/index.html')).href;
  await page.goto(fixtureUrl);
  await loc('cover').waitFor({state:'hidden',timeout:15000});
  const capture=async()=>{
    await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
    // Sample below the translucent header, which is taller in comparison mode.
    return Promise.all([135,435].map(x=>page.screenshot({clip:{x,y:200,width:230,height:180}})));
  };
  assert(await loc('compareTools').isHidden());
  assert.match(await page.textContent('#brand p'),/Concept V04/);
  await page.goto(fixtureUrl+'#exterior');
  const samples={initial:await capture()};
  await loc('changes').click();
  await page.click('#revisions summary');
  await page.locator('#revisionList button').filter({hasText:'Test finish'}).click();
  for(const mode of ['vincy','current','split']){
    await page.click('[data-version="'+mode+'"]');
    samples[mode]=await capture();
  }
  await page.click('[data-version="vincy"]');
  await loc('endCompare').click();
  samples.closed=await capture();
  await page.reload();
  await loc('cover').waitFor({state:'hidden',timeout:15000});
  samples.reloaded=await capture();
  for(const side of [0,1]){
    for(const state of ['initial','closed','reloaded']){
      assert(samples[state][side].equals(samples.current[side]),'Expected current V04 for '+state);
    }
    assert(!samples.current[side].equals(samples.vincy[side]),'Designs must differ on side '+side);
    assert(samples.split[side].equals(samples[side?'vincy':'current'][side]),'Wrong revision or changed camera on side '+side);
  }
  assert.deepEqual(errors,[]);
  console.log('Verified current V04 on entry, closing and refresh, and correct pixels on both sides of an edited model.');
}finally{
  await browser.close();
  rmSync(temp,{recursive:true,force:true});
}
