// Run after npm --prefix web run build. Both the tour and the edited
// comparison fixture run offline. The fixture never touches the real export.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {cpSync,mkdirSync,mkdtempSync,readFileSync,rmSync,symlinkSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,basename} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {chromium,webkit} from 'playwright';

const root=fileURLToPath(new URL('../',import.meta.url));
const shots=join(root,'web/checks');
mkdirSync(shots,{recursive:true});
const read=file=>readFileSync(join(root,file));
assert(read('docs/index.html').equals(read('output/house/index.html')));
const changes=JSON.parse(read('vincy/changes.json'));
const temp=mkdtempSync(join(tmpdir(),'eden-comparison-'));
const safari=process.argv.includes('--webkit');
const browser=safari?await webkit.launch({executablePath:webkit.executablePath()}):
  await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try{
  const page=await browser.newPage({viewport:{width:1160,height:755},reducedMotion:'reduce',offline:true});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  page.on('request',req=>{if(!/^(file|data):/.test(req.url()))errors.push(req.url());});
  const loc=id=>page.locator('#'+id);
  const shot=name=>page.screenshot({path:join(shots,name+(safari?'-webkit':'')+'.png')});
  const pressed=selector=>page.getAttribute(selector,'aria-pressed');
  const reachable=async selector=>assert(await page.locator(selector).evaluate(el=>{
    const r=el.getBoundingClientRect();
    return r.width>0&&r.left>=0&&r.right<=innerWidth&&el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
  }),selector+' is obscured at '+page.viewportSize().width);
  const url=pathToFileURL(join(root,'docs/index.html')).href;
  await page.goto(url);
  await loc('cover').waitFor({state:'hidden',timeout:15000});
  await reachable('#changes');
  await shot('changes-entry');
  await loc('changes').click();
  assert.equal(await pressed('[data-version="split"]'),'true');
  assert.equal(await loc('sameDesign').isVisible(),!changes.length);
  assert.equal(await loc('revisionList').locator('button').count(),changes.length);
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
  console.log('Desktop and phone controls, divider, deep links, layers and room continuity passed.');

  // Tint both sides of the facade in a temporary proposal. Verify actual
  // rendered pixels against the two single-view renders, away from controls.
  const source=join(temp,'web');
  cpSync(join(root,'web'),source,{recursive:true,filter:p=>!['node_modules','checks'].includes(basename(p))});
  symlinkSync(join(root,'web/node_modules'),join(source,'node_modules'),'dir');
  cpSync(join(root,'vincy/r03'),join(temp,'vincy/r03'),{recursive:true});
  mkdirSync(join(temp,'docs/studies'),{recursive:true});
  mkdirSync(join(temp,'docs/files'));
  mkdirSync(join(temp,'output/house'),{recursive:true});
  const fixture=JSON.parse(read('vincy/r03/scene.json'));
  fixture.materials.white='#ab1842';
  fixture.materials.wall='#ab1842';
  writeFileSync(join(temp,'output/house/scene.json'),JSON.stringify(fixture));
  writeFileSync(join(temp,'docs/studies/offsets.json'),read('vincy/r03/offsets.json'));
  writeFileSync(join(temp,'vincy/changes.json'),JSON.stringify([
    {title:'Test finish',detail:'Temporary colour for regression testing',view:'exterior'}
  ]));
  execFileSync(process.execPath,['build.mjs'],{cwd:source});
  await page.setViewportSize({width:800,height:540});
  await page.goto(pathToFileURL(join(temp,'docs/index.html')).href+'#changes');
  await loc('cover').waitFor({state:'hidden',timeout:15000});
  await page.click('#revisions summary');
  await page.click('#revisionList button');
  const samples={};
  for(const mode of ['vincy','current','split']){
    await page.click('[data-version="'+mode+'"]');
    await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
    samples[mode]=await Promise.all([135,435].map(x=>page.screenshot({clip:{x,y:160,width:230,height:220}})));
  }
  for(const side of [0,1]){
    assert(!samples.current[side].equals(samples.vincy[side]),'Designs must differ on side '+side);
    assert(samples.split[side].equals(samples[side?'vincy':'current'][side]),'Wrong revision or changed camera on side '+side);
  }
  assert.deepEqual(errors,[]);
  console.log('Edited model and pinned reference render at the same angle, with correct pixels on each side.');
}finally{
  await browser.close();
  rmSync(temp,{recursive:true,force:true});
}
