import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {navigation} from './navigation.js';
const read=p=>JSON.parse(readFileSync(new URL('../vincy/'+p,import.meta.url)));
const house=read('scene.json'),r03=read('r03/scene.json'),nav=navigation(house);
const rooms=Object.fromEntries(house.rooms.map(r=>[r.name,r]));
const sf=m=>m/.3048**2;
assert(sf(house.areas.main)>=3000&&sf(house.areas.main)<=3200);
assert(Math.abs(house.areas.main-(2*house.width*house.depth-1.25*2.55))<.001);
assert(sf(rooms['Master bedroom'].area)>=240&&sf(rooms['Master bedroom'].area)<=260);
assert.equal(rooms['Bedroom 1'].area,rooms['Bedroom 3'].area);
assert(rooms['Bedroom 3'].area>16.31);
for(const [name,l,east,south] of [
  ['Living',0,true,false],['Bedroom 1',0,false,false],['Master bedroom',1,false,false],
  ['Family lounge',1,true,false],['Bedroom 3',1,false,true],['Office / theatre',1,true,true]]){
  const room=rooms[name], [x,y]=room.label;
  assert.equal(room.level,l);
  assert.equal(x>house.width/2,east,name);
  assert.equal(y>house.depth/2,south,name);
}
assert.deepEqual(rooms['Office WC'].rect,rooms['Common WC'].rect);
assert.deepEqual(house.site.tank,r03.site.tank);
assert.deepEqual(house.solar,r03.solar);
const objects=name=>house.objects.filter(o=>o.name===name);
assert.equal(objects('PV module').length,house.solar.count);
assert.equal(objects('Shower tray').length,3);
const within=({center:[x,y],level},room)=>{const [a,b,c,d]=room.rect;return level===room.level&&x>a&&x<c&&y>b&&y<d};
for(const name of ['Bath 1','Master bath','Bath 3']){
  assert.equal(objects('Shower tray').filter(o=>within(o,rooms[name])).length,1);
}
for(const name of ['Common WC','Office WC']){
  assert(objects('WC').some(o=>within(o,rooms[name])));
  assert(!objects('Shower').some(o=>within(o,rooms[name])));
}
for(const name of ['Dishwasher','Fridge','Hob','Oven','OTG','Washer','Cleaning press','Bamboo fence',
  'Coffee canopy','Locker grille','Reading bench'])assert(objects(name).length,name);
const failures=[];
for(const v of nav.places)if(!nav.clear(v.eye[0],v.eye[1],v.level))failures.push('Blocked '+v.name);
// Test whole routes through the level doors as well as isolated viewpoints.
for(let l=0;l<3;l++){
  const queue=[[73,70]],seen=new Set();
  while(queue.length){
    const [a,b]=queue.pop(),key=a+'_'+b;
    if(seen.has(key)||!nav.clear(a/10,b/10,l))continue;
    seen.add(key);
    for(const [i,j] of [[0,1],[0,-1],[1,0],[-1,0]])queue.push([a+i,b+j]);
  }
  for(const v of nav.places.filter(v=>v.level===l)){
    if(!seen.has(Math.round(v.eye[0]*10)+'_'+Math.round(v.eye[1]*10)))failures.push('Unreachable '+v.name);
  }
}
for(const level of [0,1]){
  const pos={x:7.25,y:6.45,level};
  nav.move(pos,-3.7,0);nav.move(pos,0,1.31);nav.move(pos,3.7,0);
  assert.equal(pos.level,level+1);
  nav.move(pos,-3.7,0);nav.move(pos,0,-1.31);nav.move(pos,3.7,0);
  assert.equal(pos.level,level);
}
for(const [x,y,u,v] of [[18,7.22,7.48,7.22],[7.76,5.32,7.76,-1.44],
   [8.39,10.85,8.39,12.54],[1.39,9.59,1.39,6.62],[1.39,6.62,-.71,6.62],
   [4.98,10.79,3.59,10.79],[9.17,9.31,10.61,9.31]]){
  const p={x,y,level:0};nav.move(p,u-x,v-y);
  if(Math.hypot(p.x-u,p.y-v)>.01)failures.push('Blocked route '+[x,y,u,v]+' at '+[p.x,p.y]);
}
assert.deepEqual(failures,[]);
console.log(nav.places.length+' reachable Vincy views. Bedrooms, WCs, areas, kitchen, stairs, courtyards and services checked.');
