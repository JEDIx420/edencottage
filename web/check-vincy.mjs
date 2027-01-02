import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {navigation} from './navigation.js';
const read=p=>JSON.parse(readFileSync(new URL('../vincy/'+p,import.meta.url)));
const house=read('scene.json'),r03=read('r03/scene.json'),nav=navigation(house);
const rooms=Object.fromEntries(house.rooms.map(r=>[r.name,r]));
const sf=m=>m/.3048**2;
const accepted=read('accepted/scene.json');
const bounds=o=>[...o.center.slice(0,2).map((v,i)=>v-o.size[i]/2),...o.center.slice(0,2).map((v,i)=>v+o.size[i]/2)];
const footprint=(name,level)=>house.objects.filter(o=>o.name===name&&o.level===level);
const slabArea=level=>footprint('Floor slab',level).filter(o=>o.center[1]>=0||o.center[0]>4.35)
  .reduce((a,o)=>a+o.size[0]*o.size[1],0);
assert(sf(house.areas.main)>=3000&&sf(house.areas.main)<=3300);
assert(Math.abs(house.areas.main-slabArea(0)-slabArea(1)-house.areas.bays-house.stair.width*(house.stair.landing+house.stair.run))<.001);
function polygonArea(outline){
  const sum=outline.reduce((a,[x,y],i)=>{const [u,v]=outline[(i+1)%outline.length];return a+x*v-u*y},0);
  return Math.abs(sum)/2;
}
assert.deepEqual(house.plot,accepted.plot);
assert.deepEqual(house.road,accepted.road);
assert.equal(accepted.rooms.length,house.rooms.length);
for(const old of accepted.rooms){
  const {rect:[x,y,u,v],outline,area}=rooms[old.name];
  assert(Math.abs(area-(outline?polygonArea(outline):(u-x)*(v-y)))<.0001,old.name);
  if(!['North courtyard','South courtyard','Porch','Master balcony','Office balcony','Drying yard'].includes(old.name))
    assert(area>=old.area-.001,old.name+' lost area');
}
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
const tank=house.site.tank;
tank.forEach((n,i)=>near(n-(i%2?1.1:0),r03.site.tank[i]));
assert(tank[1]>house.site.courts[1][3]&&house.site.carport[1]>house.site.courts[1][3]);
assert.deepEqual(house.site.walkGate,accepted.site.walkGate);
assert.deepEqual(house.site.pedestrianGate,accepted.site.pedestrianGate);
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
  near(h,i&&house.ventilation?2.36:3.1);near(z-h/2,house.heights[level]);
  if(!i){near(x-w/2,a);near(x+w/2,c);near(y-d/2,e)}
  else{near(x+w/2,a);near(y-d/2,b);near(y+d/2,e)}
}
if(house.ventilation){
  const {west,run,depth,height}=house.ventilation;
  const volume=parts=>parts.reduce((sum,{size:[x,y,z]})=>sum+x*y*z,0);
  const original=accepted.objects.filter(o=>o.name==='Wardrobe');
  near(run,15.20);near(depth,.6096);near(height,3.1);
  const loss=west.filter(w=>w.level).reduce((sum,w)=>sum+(w.end-w.start)*(w.head-w.sill)*depth,0);
  const retained=volume([...cabinets,...objects('Loft carcass')]);
  near(retained,run*depth*height-loss);
  assert(retained>volume(original));
  assert.deepEqual(cabinets.slice(0,2).map(o=>o.size.slice(0,2)),original.slice(0,2).map(o=>o.size.slice(0,2)));
  for(const name of ['Kitchen counter','Pantry cabinet','Window seat','Study desk','Office storage','Work desk']){
    const sizes=list=>list.map(o=>o.size.slice().sort((a,b)=>a-b));
    assert.deepEqual(sizes(objects(name)),sizes(accepted.objects.filter(o=>o.name===name)),name);
  }
  assert.equal(objects('Vent rail').length,7);
  for(const {level,start,end,sill,head} of west){
    const wall=house.walls.find(w=>w.level===level&&w.a[0]===.1&&w.b[0]===.1&&w.openings.some(o=>o.air));
    const opening=wall.openings.find(o=>o.air&&Math.abs(o.start+wall.a[1]-start)<.001);
    near(opening.w,end-start);near(opening.sill,sill);near(opening.h,head-sill);
    assert(objects('Pivot louvre').some(o=>o.level===level&&o.center[0]===.1&&o.center[1]>start&&o.center[1]<end));
    for(const o of house.objects.filter(o=>o.level===level&&o.center&&o.category!=='window')){
      const [x,y,z]=o.center,[w,d,h]=o.size;
      if(x-w/2>(level?.84:.22)||x+w/2<0||y-d/2>=end-.001||y+d/2<=start+.001)continue;
      assert(z-h/2>=head+level*3.3-.001||z+h/2<=sill+level*3.3+.001,'Vent blocked by '+o.name);
    }
  }
  console.log('Three clear west air paths. Wardrobe volume retained '+(retained/volume(original)*100).toFixed(2)+'%.');
}
assert.equal(objects('Window seat').length,2);
for(const name of ['Chair','Reading bench','Sofa','Bamboo fence','Coffee table'])
  assert(!objects(name).some(o=>within(o,rooms['South courtyard'])));
assert.equal(objects('Garden stone').length,27);
assert.equal(house.curtains.length,house.walls.flatMap(w=>w.openings).filter(o=>['window','slider'].includes(o.kind)&&!o.air).length-5);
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
// V03. Verify projected edges, storage, working clearances and door hardware
// against generated geometry, independently of labels or descriptions.
const ft=.3048,inch=ft/12;
const top=o=>o.center[2]+o.size[2]/2-house.heights[o.level];
near(sf(rooms['South courtyard'].area),160);
near(house.site.compoundHeight/ft,7.5);
for(const cap of objects('Compound cap'))near(cap.center[2]+cap.size[2]/2-house.site.grade,7.5*ft);
const roof=objects('Court canopy')[0];
for(const i of [0,1]){
  assert(roof.center[i]-roof.size[i]/2<=rooms['South courtyard'].rect[i]);
  assert(roof.center[i]+roof.size[i]/2>=rooms['South courtyard'].rect[i+2]);
}
assert(!objects('Chair').some(o=>o.level===2));
assert(!objects('Cafe table').length&&!objects('Sill planter').length);
assert(objects('Living display').every(o=>o.level===0));
assert(!objects('Media wall').some(o=>o.level===1));
for(const [name,n] of [['Guitar mount',4],['Ukulele mount',2],['Amp socket',1],['Wardrobe mirror',3],
  ['Study desk',3],['Study shelf',6],['Study drawer',9],['Linen drawer',8],['Seat pad',2],
  ['Desk socket',5],['Work desk',2],['Grommet',2],['Cable tray',2],['Office storage',1],
  ['Delivery hatch',1],['Collection lock',1],['Gate motor',1],['Gate receiver',1],['Lock bolt',3]])
  assert.equal(objects(name).length,n,name);
for(const name of ['Compound jali','Court jali','Green bamboo','Projection wall','Appliance garage',
  'Crockery front','Utility loft','Library doors'])assert(objects(name).length,name);
for(const name of ['Office storage','Library doors','Closed loft','Kitchen upper','Utility loft','Utility upper'])
  for(const o of objects(name))near(top(o),3.10);
for(const o of objects('Study desk')){
  near(Math.max(...o.size)/inch,45);
  near(Math.min(...o.size.slice(0,2))/inch,22);
}
for(const o of objects('Study drawer'))assert(top(o)-o.size[2]>.14);
for(const o of objects('Seat pad')){
  near(o.size[1]/inch,21);near(top(o)/inch,18.5);
  assert(o.level?o.center[1]+o.size[1]/2>house.depth:o.center[1]-o.size[1]/2<0);
}
near(objects('Office storage')[0].size[0]/ft,1.5);
near(objects('Office storage')[0].size[1],3.55);
const mediaFace=bounds(objects('Office storage')[0])[2];
for(const [x,y,u,v] of house.workBays){
  near((u-x)/inch,40);near((v-y)/ft,5);
  assert(x-mediaFace>.45);
  assert(nav.clear(x+.1,(y+v)/2,1));
}
for(const chair of objects('Desk chair'))assert(bounds(chair)[0]-mediaFace>=3*ft);
const cabinet=objects('Crockery front')[0],table=objects('Dining table')[0];
assert(bounds(cabinet)[0]-bounds(table)[2]>1.30);
for(const level of [0,1]){
  const wc=rooms[level?'Office WC':'Common WC'];
  assert(house.walls.some(w=>w.level===level&&w.a[1]===w.b[1]&&w.a[1]>house.depth-.2&&
    w.openings.some(o=>o.kind==='window'&&w.a[0]+o.start>wc.rect[0])));
  assert(!house.walls.some(w=>w.level===level&&w.a[0]>house.width-.2&&w.a[0]===w.b[0]&&
    w.openings.some(o=>o.kind==='window'&&w.a[1]+o.start>wc.rect[1])));
}
// Full quarter-circle sweep of each physical door, including the bedroom
// and utility entrances. Test the leaf thickness against furniture boxes.
const doors=house.walls.flatMap(w=>w.openings.filter(o=>o.kind==='door'));
assert.equal(doors.length,objects('Door leaf').length);
assert.equal(house.portals.length,doors.length+1);
assert(objects('Door leaf').every(o=>house.portals[o.hinge]));
for(const leaf of objects('Door leaf')){
  const {pivot:[a,b],turn,span,angle:maxAngle=90}=house.portals[leaf.hinge];
  const horizontal=span[1]===span[3],length=leaf.size[horizontal?0:1];
  const block=house.objects.filter(o=>o.level===leaf.level&&o.category==='furniture'
    &&top(o)>.05&&top(o)-o.size[2]<2.30&&Math.abs(o.center[0]-a)<length+.04+o.size[0]/2
    &&Math.abs(o.center[1]-b)<length+.04+o.size[1]/2);
  for(let angle=0;angle<=maxAngle;angle+=2){
    const t=turn*angle*Math.PI/180;
    for(let i=0;i<=50;i++){
      const d=length*(i/50-.5);
      const dx=leaf.center[0]-a+(horizontal?d:0),dy=leaf.center[1]-b+(horizontal?0:d);
      const x=a+dx*Math.cos(t)+dy*Math.sin(t),y=b+dy*Math.cos(t)-dx*Math.sin(t);
      for(const o of block)assert(Math.abs(o.center[0]-x)>=o.size[0]/2+.027||
        Math.abs(o.center[1]-y)>=o.size[1]/2+.027,'Door at '+[a,b]+' hits '+o.name);
    }
  }
}
// Sweep all corners of the pedestrian gate and its hardware past the parcel panel,
// porch stairs and hinge pier. The pull rotates past the pier on its garden side.
const frontStep=Math.max(...objects('Porch tread').map(o=>o.center[0]+o.size[0]/2));
const [latch,post]=house.site.walkGate;
const {pivot:[px,py],turn:direction}=house.portals[0];
assert(Number.isFinite(frontStep)&&objects('Pedestrian gate').every(o=>o.hinge===0));
for(const part of house.objects.filter(o=>o.hinge===0)){
  for(let angle=0;angle<=90;angle+=1){
    const a=direction*angle*Math.PI/180;
    for(const i of [-.5,.5])for(const j of [-.5,.5]){
      const dx=part.center[0]+i*part.size[0]-px,dy=part.center[1]+j*part.size[1]-py;
      const x=px+dx*Math.cos(a)+dy*Math.sin(a),y=py-dx*Math.sin(a)+dy*Math.cos(a);
      assert(x>frontStep&&y>latch&&(y<post||x<14.65),part.name+' obstructed at '+angle+'°');
    }
  }
}
const [gx,ga,gb,travel]=house.site.motorGate;
near(gb-ga,6.65);
for(const panel of objects('Vehicle gate')){
  assert(panel.motor===1||panel.motor===-1);
  const pos=panel.center[1]+travel*panel.motor;
  assert(pos+panel.size[1]/2<=ga||pos-panel.size[1]/2>=gb);
  assert(pos-panel.size[1]/2>house.site.pedestrianGate[3]&&pos+panel.size[1]/2<house.site.compoundAxis[2][1]);
}
const {entrances}=await import('./fittings.js');
const mock=house.objects.filter(o=>o.hinge!==undefined||o.motor).map(o=>({
  portal:house.portals[o.hinge],motor:o.motor,mesh:{position:{z:0},rotation:{y:0}}}));
const swing=entrances(house,mock);
for(const {portal,mesh} of mock.filter(o=>o.portal)){
  const [x,y,u,v]=portal.span;
  swing(true,{x:(x+u)/2,y:(y+v)/2,level:portal.level},0);near(Math.abs(mesh.rotation.y),(portal.angle||90)*Math.PI/180);
  swing(false,null,0);near(mesh.rotation.y,0);
}
swing(true,{x:gx,y:(ga+gb)/2,level:0},0);
for(const gate of mock.filter(o=>o.motor))near(Math.abs(gate.mesh.position.z),travel);
swing(false,null,0);
for(const gate of mock.filter(o=>o.motor))near(gate.mesh.position.z,0);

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
for(const [x,y,u,v,level=0] of [[18,7.52,7.30,7.52],[7.47,5.32,7.47,-2.67],
   [5.12,12.96,5.12,14.68],[1.86,10.76,1.86,7.03],[1.86,7.03,-.71,7.03],
   [4.87,12.77,3.59,12.77],[9.30,11.22,9.30,12.82],[7.72,12.62,9.12,12.62,1],
   [7.52,12.80,7.52,15.3,1],[2.08,1.44,2.08,-.96,1],[4.27,15.03,4.27,17.8],
   [2.56,12.64,2.56,10.76],[2.56,10.76,1.86,10.76],[7.42,6.50,7.42,7.62,2],[7.42,7.62,9.1,7.62,2],
   [7.31,7.13,9.52,7.13,1],[18,19.925,12.8,19.925],[8.29,10.13,7.1,10.13,1]]){
  const p={x,y,level};nav.move(p,u-x,v-y);
  if(Math.hypot(p.x-u,p.y-v)>.01)failures.push('Blocked route '+[x,y,u,v]+' at '+[p.x,p.y]);
}
// V04 keeps the two remaining decks but stops at the two new east guards.
for(const y of [2.1,7.13])assert(!nav.clear(house.width+.30,y,1),'Walk through east guard');
assert.equal(house.site.balconies.length,2);
assert(!objects('Drying slab').length&&!objects('Drying screen').length);
assert(objects('Handrail').filter(o=>o.category==='rail').every(o=>top(o)>1.28));
const east=house.plot[1][0],gateInside=Math.min(...objects('Pedestrian gate').map(o=>bounds(o)[0]));
for(const depth of [east-house.width,gateInside-frontStep,14.70-house.width]){
  assert(depth/ft>=15&&depth/ft<=18,depth+' m front yard');
}
near(house.site.entryAxis,(latch+post)/2);
const front=house.portals.find(o=>o.name==='Front door');
near((front.span[1]+front.span[3])/2,house.site.entryAxis);
assert.deepEqual(failures,[]);
console.log(nav.places.length+' reachable Vincy views. Bedrooms, WCs, areas, kitchen, stairs, courtyards and services checked.');
