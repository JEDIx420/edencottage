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
const near=(a,b)=>assert(Math.abs(a-b)<.001,`${a} expected ${b}`);
for(const [name,w,d] of [['Bath 1',6,8],['Bath 3',6,8],['Master bath',8,6],
  ['Common WC',4,6],['Office WC',4,6],['Kitchen',14,12]]){
  const [x,y,u,v]=rooms[name].rect;
  near((u-x)/.3048,w);near((v-y)/.3048,d);near(sf(rooms[name].area),w*d);
}
near(sf(rooms['Bedroom 1'].area),200);
assert(sf(rooms.Utility.area)>88);
for(const name of ['Dressing room','Handwash','Pantry'])assert(!rooms[name]);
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
  assert(objects('Washbasin').some(o=>within(o,rooms[name])));
  assert(objects('WC').some(o=>within(o,rooms[name])));
  assert(!objects('Shower').some(o=>within(o,rooms[name])));
}
for(const name of ['Dishwasher','Fridge','Hob','Oven','OTG','Washer','Cleaning press','Bamboo fence',
  'Court canopy','Locker grille','Reading bench','Dryer','Folding counter','Pantry cabinet',
  'Fixed glass','Bamboo culm','Garden stone'])assert(objects(name).length,name);
const [n,,s]=objects('Kitchen counter').filter(o=>o.mat==='marble');
near(n.size[1]/.3048,2);near(s.size[1]/.3048,2);
near((s.center[1]-n.center[1]-(s.size[1]+n.size[1])/2)/.3048,4.5);
const cabinets=objects('Wardrobe');
assert.equal(cabinets.length,3);
for(const [i,name] of ['Bedroom 1','Master bedroom','Bedroom 3'].entries()){
  const {center:[x,y,z],size:[w,d,h],level}=cabinets[i];
  const [a,b,c,e]=rooms[name].rect;
  near(h,3.1);near(z-h/2,house.heights[level]);
  if(!i){near(x-w/2,a);near(x+w/2,c);near(y-d/2,e)}
  else{near(x+w/2,a);near(y-d/2,b);near(y+d/2,e)}
}
for(const name of ['Bedroom 1','Bedroom 3'])assert(objects('Window seat').some(o=>within(o,rooms[name])));
for(const name of ['Chair','Reading bench','Sofa','Bamboo fence','Coffee table'])
  assert(!objects(name).some(o=>within(o,rooms['South courtyard'])));
assert.equal(objects('Garden stone').length,32);
assert.equal(house.curtains.length,house.walls.flatMap(w=>w.openings).filter(o=>['window','slider'].includes(o.kind)).length-5);
for(const {x,y,level} of house.curtains)for(const name of ['Bath 1','Bath 3','Master bath','Office WC','Common WC'])
  assert(!within({center:[x,y],level},rooms[name]),name);
assert.equal(objects('Blackout track').length,house.curtains.length);
assert(!objects('Washbasin').some(o=>!['Bath 1','Bath 3','Master bath','Common WC','Office WC'].some(name=>within(o,rooms[name]))));
const panes=[...objects('Fixed glass'),...objects('Dining glass')];
assert.equal(panes.length,4);
for(const pane of panes)near(pane.center[1]+pane.slide,panes[0].center[1]);
const [track,start,end]=house.site.diningSlider;
near((end-start)/.3048,12);
assert(!house.objects.some(o=>o.name==='Wall'&&o.center[0]===track&&o.center[1]>start&&o.center[1]<end));
assert(house.plants.some(p=>p.kind==='bamboo'&&p.y>25));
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
  const pos={x:7.25,y:7.78,level};
  nav.move(pos,-3.7,0);nav.move(pos,0,-1.31);nav.move(pos,3.7,0);
  assert.equal(pos.level,level+1);
  nav.move(pos,-3.7,0);nav.move(pos,0,1.31);nav.move(pos,3.7,0);
  assert.equal(pos.level,level);
}
for(const [x,y,u,v,level=0] of [[18,7.22,7.48,7.22],[7.76,5.32,7.76,-1.44],
   [8.39,10.85,8.39,12.54],[1.86,9.06,1.86,7.03],[1.86,7.03,-.71,7.03],
   [4.98,10.79,3.59,10.79],[10.86,9.31,10.86,11.26],[10.86,9.31,10.86,11.26,1],
   [9.39,11.26,9.39,13.75,1],[2.08,1.44,2.08,-.96,1],[4.42,13.6,4.42,15.8],
   [2.56,10.94,2.56,9.06],[2.56,9.06,1.86,9.06],[7.42,6.50,7.42,7.62,2],[7.42,7.62,9.1,7.62,2]]){
  const p={x,y,level};nav.move(p,u-x,v-y);
  if(Math.hypot(p.x-u,p.y-v)>.01)failures.push('Blocked route '+[x,y,u,v]+' at '+[p.x,p.y]);
}
assert.deepEqual(failures,[]);
console.log(nav.places.length+' reachable Vincy views. Bedrooms, WCs, areas, kitchen, stairs, courtyards and services checked.');
