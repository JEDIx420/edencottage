import {chromium} from 'playwright';
import {mkdirSync,readFileSync} from 'node:fs';
import {navigation} from './navigation.js';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const model=JSON.parse(readFileSync('../output/house/scene.json','utf8'));
const nav=navigation(model);
for(const v of nav.places)assert(nav.clear(v.eye[0],v.eye[1],v.level),'Blocked preset '+v.name);
assert(model.rooms.every(r=>nav.places.some(p=>p.room===r)),'Missing a room preset');
// Sample routes from the stair exit on each level through all door openings.
for(let l=0;l<3;l++){
  const queue=[[63,64]],cells=new Set();
  while(queue.length){
    const [a,b]=queue.pop(),key=a+'_'+b;
    if(cells.has(key)||!nav.clear(a/10,b/10,l))continue;
    cells.add(key);
    for(const [i,j] of [[0,1],[0,-1],[1,0],[-1,0]])queue.push([a+i,b+j]);
  }
  for(const v of nav.places.filter(p=>p.level===l)){
    assert(cells.has(Math.round(v.eye[0]*10)+'_'+Math.round(v.eye[1]*10)),'No path to '+v.name);
  }
}
console.log(nav.places.length+' reachable presets on three storeys');
for(let i=0;i<=1;i++){
  let p={level:i,x:5.24,y:6.4};
  nav.move(p,0,-3.57);nav.move(p,1.25,0);nav.move(p,0,3.57);
  assert.equal(p.level,i+1,JSON.stringify(p));
  nav.move(p,0,-3.57);nav.move(p,-1.25,0);nav.move(p,0,3.57);
  assert.equal(p.level,i,JSON.stringify(p));
}
let p={level:0,x:5.78,y:-1.18};
nav.move(p,0,6);
assert.ok(p.y>1.6&&p.y<2.2,JSON.stringify(p));
mkdirSync('checks',{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']});
try {
const page=await browser.newPage({viewport:{width:1320,height:860},deviceScaleFactor:1});
const errors=[];
page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text());console.log(msg.type(),msg.text().slice(0,2500));});
page.on('pageerror',e=>{errors.push(e.message);console.error(e);});
page.on('request',r=>{if(!r.url().match(/^(file|data):/))errors.push('Network request '+r.url());});
const capture=async name=>{await page.waitForTimeout(950);await page.screenshot({path:'checks/'+name+'.png'});console.log('Captured',name);};
await page.goto(new URL('../output/house/index.html',import.meta.url).href);
await capture('entry');
if(errors.length)throw new Error(errors.join('\n').slice(0,2000));
await page.click('[data-level="0"]');
await capture('ground');
await page.click('#labels');
await page.locator("#tags").waitFor({state:"hidden",timeout:2000});
assert.equal(await page.locator('#tags').isVisible(),false);
await page.click('#labels');
await page.locator('#tags button').filter({hasText:'Kitchen'}).first().click();
await capture('Kitchen');
assert.equal(await page.textContent('#where'),'Kitchen');
await page.click('#orbit');
await page.click('#walk');
await capture('inside');
await page.keyboard.down('w');await page.waitForTimeout(1100);await page.keyboard.up('w');
await capture('moved');
for(const room of ['Living','Bedroom 2','Office / theatre','Sky lounge']){
  await page.click('#rooms');
  await page.locator('#placeList button').filter({hasText:room}).first().click();
  await capture(room.replace(/[^a-zA-Z0-9]+/g,'-'));
}
await page.click('#tour');await page.waitForTimeout(700);await page.click('#tour');
await page.click('#reset');
await page.setViewportSize({width:390,height:844});
await capture('phone');
await page.click('[data-level="1"]');await capture('phone-level');
await page.click('#rooms');await capture('phone-rooms');
await page.locator('#placeList button').filter({hasText:'Bedroom 3'}).first().click();
await capture('phone-walk');
const rect=await page.locator('#stick').boundingBox();
const map=await page.locator('#plan').screenshot();
await page.mouse.move(rect.x+rect.width/2,rect.y+9);
await page.mouse.down();await page.waitForTimeout(470);await page.mouse.up();
assert(!map.equals(await page.locator('#plan').screenshot()),'Joystick did not move');
await page.click('[data-level="2"]');
await capture('phone-roof');
await page.click('#orbit');
await capture('phone-roof-cutaway');
assert.equal(errors.length,0,errors.join('\n'));
}finally{await browser.close();}
