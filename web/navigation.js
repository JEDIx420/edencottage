/* Plan coordinates are east and south in metres. A person is a disc swept
   against wall segments; door and sliding panel openings are omitted. */
export const levelNames=['Ground floor','First floor','Roof terrace'];
export const walkSlug=name=>'walk/'+name.toLowerCase().replace(/[^a-z0-9]+/g,'-');
export const clamp=(x,min,max)=>Math.min(Math.max(x,min),max);
export function navigation(model){
  const walls=[[],[],[]],furniture=[[],[],[]],sliders=[],st=model.stair;
  // Local stair coordinates are (across the flights, along the run).
  const across=st.alongX?(x,y)=>y:(x,y)=>x, along=st.alongX?(x,y)=>x:(x,y)=>y;
  const left=across(st.x,st.y),right=left+st.width,mid=(left+right)/2;
  const radius=.192,back=along(st.x,st.y),start=back+st.landing,end=start+st.run;
  const site=model.site, ring=site.compoundAxis, street=model.road[0][0];
  const {courts,extensions=[]}=site;
  const inside=(x,y,[a,b,c,d])=>x>=a&&x<=c&&y>=b&&y<=d;
  const footprint=[[0,0,model.width,model.depth],...extensions];
  const onPlate=(x,y)=>footprint.some(box=>inside(x,y,box));
  // Sample every corner of the walking footprint. Adjoining rectangles
  // meet without a barrier, including across the two northern returns.
  function supported(x,y,margin) {
    return onPlate(x-margin,y-margin)&&onPlate(x+margin,y-margin)&&
      onPlate(x-margin,y+margin)&&onPlate(x+margin,y+margin);
  }
  const [stairWest,stairEast]=site.gardenStair||[3.92,5.10];
  const parking=site.carport||[5.14,15.08,11.58,21.36];
  const north=Math.min(0,...extensions.map(b=>b[1]));
  const roofEdges=[];
  const courtLinks=[];
  const approach=extensions.length?
    [site.landing[0],site.landing[1],street,site.landing[3]]:
    [site.landing[0],6.22,15.1,8.22];
  const siteBlocks=[
    ...footprint.map(box=>[box,'#284c42']),
    ...(extensions.length?[[courts[0],'#dadbca'],[courts[1],'#dadbca'],[site.driveApron,'#dadbca']]:[]),
    [parking,'#808e82'],[site.pond,'#4d97ac'],[site.run,'#bc9368'],[site.tank,'#9faaa0'],[approach,'#fcf8e8']
  ];
  const roomLists=model.heights.map((_,l)=>model.rooms.filter(r=>r.level===l).sort((a,b)=>a.area-b.area));
  const rect=(l,x,y,u,v)=>walls[l].push([x,y,u,v]);
  for(const {level,a:[x,y],b:[u,v],t,openings} of model.walls){
    const horizontal=y===v,half=t/2;
    let p=0;
    function wall(to){
      if(to<=p)return;
      if(horizontal)rect(level,x+p,y-half,x+to,y+half);
      else rect(level,x-half,y+p,x+half,y+to);
    }
    for(const o of openings.slice().sort((a,b)=>a.start-b.start)){
      if(o.kind==='window')continue;
      wall(o.start);
      if(o.kind==='slider')sliders.push({level,x,y,horizontal,a:o.start,b:o.start+o.w});
      p=o.start+o.w;
    }
    wall(u-x+v-y);
  }
  // Gates and the house are separate barriers. Keep the partly open pedestrian
  // gate as drawn. The vehicle leaves retract in Walk.
  rect(0,...site.pondGuard);
  rect(0,...site.run);
  rect(0,...(site.gardenBench||[5.43,22.32,7.63,22.81]));
  rect(0,...(site.carportScreen||[5.46,15.48,5.60,20.93]));
  for (const [lo,hi] of [[ring[1][1],site.walkGate?.[0]??6.60],[site.walkGate?.[1]??7.84,site.vehicleGate[1]],[site.vehicleGate[3],ring[2][1]]])
    rect(0,14.53,lo,14.98,hi);
  const blocks=new Set(['Wardrobe','Fridge','Library','Tea table','Piano','Piano bench','Lookout bench','Shower screen','Pergola post','Carport post',
    'Sofa','Coffee table','Bed','Kitchen counter','Dining table','Chair','Low console','Window seat','Work desk',
    'Washbasin','Washer','Utility counter','AV unit','Reading bench','Cafe table','WC','Nightstand','Planter']);
  if(courts){
    for(const n of ['Entry storage','Oven tower','Cleaning press','Dryer','Folding counter','Media wall','Pantry cabinet','Fixed glass','Drying screen','Drying louvre','Courtyard post','Laundry sink','Bed art','Amplifier','Crockery storage',
      'Crockery front','Desk chair','Office storage','Study desk','Drawer body','Appliance garage',
      'Extra worktop','Garden ledge','Herb trough','Court plinth','Bamboo bed'])blocks.add(n);
    if(extensions.length){
      const [x,y,u]=courts[0];
      rect(0,x,y-.045,u,y+.045);
      blocks.add('Safety glazing');
    }else rect(0,6.43,-3.19,12.32,-3.10);
    rect(0,4.55,left,end,mid);
    rect(0,14.20,6.23,14.98,6.82);
    rect(0,...(site.gateMotor||[14.05,14.45,14.38,14.79]));
    rect(0,...(site.gateReceiver||[14.05,21.66,14.38,22.0]));
    if(!extensions.length)rect(1,13.02,.27,13.06,5.56);
  }
  const gardenBlocks=new Set(['Arrival bench','Arrival planter','Arrival bowl','Path marker']);
  for(const o of model.objects){
    if(extensions.length&&o.name==='Edge curb'&&o.level===2){
      const [x,y]=o.center,[w,d]=o.size;
      roofEdges.push([x-w/2,y-d/2,x+w/2,y+d/2]);
    }
    if(gardenBlocks.has(o.name)&&o.center){
      const [x,y]=o.center,[w,d]=o.size;
      furniture[0].push([x-w/2,y-d/2,x+w/2,y+d/2]);
    }
    if(o.name==='Court link'){
      const [x,y,z]=o.center,[w,d,h]=o.size;
      courtLinks.push({bounds:[x-w/2,y-d/2,x+w/2,y+d/2],height:z+h/2});
    }
    // Collide with actual occupied space, including low seating, but skip rugs and lights.
    if(o.level>=0 && o.level<=2 && blocks.has(o.name) && (!courts||o.center[2]-o.size[2]/2<model.heights[o.level]+1.95) && o.center[2]+o.size[2]/2>model.heights[o.level]+.055){
      const [x,y]=o.center,[w,d]=o.size;
      furniture[o.level].push([x-w/2,y-d/2,x+w/2,y+d/2]);
    }
    if(o.slide!==undefined||o.category!=='window'||!o.center||/track|reveal|transom/i.test(o.name))continue;
    if(sliders.some(({level,x,y,horizontal,a,b})=>{
      if(o.level!==level)return false;
      const dx=o.center[0]-x,dy=o.center[1]-y,d=horizontal?dx:dy;
      return Math.abs(horizontal?dy:dx)<.09&&d>a&&d<b;
    }))o.category='door';
  }
  for(let l=0;l<3;l++){
    if(st.alongX){
      rect(l,back,left-.02,end,left+.02);
      rect(l,back,right-.02,end,right+.02);
      if(l===(st.returnNorth?0:2))rect(l,end-.02,left,end+.02,mid);
      if(l===(st.returnNorth?2:0))rect(l,end-.02,mid,end+.02,right);
      continue;
    }
    // Both sides of the opening are guarded, including the double-height window nook.
    for(const x of [left,right])rect(l,x-.02,l===1?.15:st.y,x+.02,end);
    if(l===2)rect(l,left,end-.02,mid,end+.03);
  }
  const lowerFlight=(x,y)=>st.returnNorth?across(x,y)>mid:across(x,y)<mid;
  const inStair=(x,y)=>across(x,y)>left&&across(x,y)<right&&along(x,y)>back&&along(x,y)<end;
  // Reduce duplicate collision tests for overlapping cushions and joinery.
  const obstacles=walls.map((row,l)=>row.concat(furniture[l].filter(([a,b,c,d],i,all)=>
    !all.some(([x,y,u,v],j)=>j!==i&&x<=a&&y<=b&&u>=c&&v>=d&&(j<i||x<a||y<b||u>c||v>d)))));
  function onSite(x,y){
    if (x>street-.05 && x<street+3.35 && y>ring[1][1] && y<ring[2][1]) return true;
    for (let i=0;i<4;i++){
      const [a,b]=ring[i],[c,d]=ring[(i+1)%4];
      const edge=i===1 ? -.25 : .35;
      if((c-a)*(y-b)-(d-b)*(x-a)<edge*Math.hypot(c-a,d-b))return false;
    }
    return true;
  }
  function grade(x,y){
    if(courts){
      // A recessed entry can descend before the facade line.
      if(x>=site.landing[0]&&y>=site.landing[1]&&y<=site.landing[3]){
        for(const [edge,h] of site.entrySteps)if(x<=edge)return h;
        return site.grade;
      }
      if(onPlate(x,y))return 0;
      if(site.utilitySteps&&x<0){
        if(y>=6.33&&y<=7.68)for(const [end,z] of site.utilitySteps)if(x>=end)return z;
        return site.grade;
      }
      const edge=courts[1][3];
      if(y>edge&&y<edge+1.08&&x>=stairWest&&x<=stairEast)return -.045-.143*Math.floor((y-edge)/.36);
      for(const link of courtLinks)if(inside(x,y,link.bounds))return link.height;
      if(courts.some(box=>inside(x,y,box)))return -.035;
      return site.grade;
    }
    if (x>=0 && x<=11.8 && y>=0 && y<=11.5) return 0;
    if (x>11.8 && y>=site.landing[1] && y<=site.landing[3]) {
      for (const [end,z] of site.entrySteps) if (x<=end) return z;
    }
    if (y>11.5 && x>=4.48 && x<=11.65) {
      if (y<13.03) return -.018;
      if (y<13.38) return -.166;
      if (y<13.73) return -.311;
    }
    return site.grade;
  }
  // Extend across the sliding door threshold, keep a body radius off the railing.
  const balconies=(site.balconies||[]).map(([a,b,c,d])=>[
    a>=model.width?a-.3:a+radius,b>=model.depth?b-.3:b+radius,
    c-radius,d===0?.3:d-radius
  ]);
  function clear(x,y,l){
    if(l===2&&!supported(x,y,.29))return false;
    if(courts&&l===1&&!supported(x,y,.22)&&!balconies.some(box=>inside(x,y,box)))return false;
    if(!courts&&l===1&&(x<.22||x>model.width-.22||y>model.depth-.28||y<(x<4.34?-1.07:.17)))return false;
    if(!courts&&l===1&&x>left&&x<right&&y<st.y)return false;
    if(l===0&&!onSite(x,y))return false;
    for(const [a,b,c,d] of obstacles[l]){
      const dx=clamp(x,a,c)-x,dy=clamp(y,b,d)-y;
      if(dx*dx+dy*dy<radius*radius)return false;
    }
    return true;
  }
  function step(p,x,y){
    const was=inStair(p.x,p.y),now=inStair(x,y);
    let l=p.level,storey=p.flight,floor=model.heights[l];
    if(!clear(x,y,l))return;
    if(now&&!was){
      if(along(p.x,p.y)<end)return;
      storey=lowerFlight(x,y)?l:l-1;
      if(storey<0||storey>=2)return;
    }
    if(now){
      const t=clamp((end-along(x,y))/st.run,0,1);
      const fraction=lowerFlight(x,y)?.5*t:1-.5*t;
      floor=model.heights[storey]+fraction*(model.heights[storey+1]-model.heights[storey]);
      l=storey+Number(fraction>.5);
      if(along(x,y)>start-radius&&Math.abs(across(x,y)-mid)<radius+.06)return;
    }else if(was){
      if(along(x,y)<end)return;
      l=storey+Number(!lowerFlight(x,y));
      floor=model.heights[l];
      storey=null;
    }else if(l===0){
      floor=grade(x,y);
    }
    Object.assign(p,{x,y,level:l,flight:storey,floor});
  }
  function move(p,dx,dy){
    const n=Math.ceil(Math.hypot(dx,dy)/.065);
    for(let i=0;i<n;i++){
      if(dx)step(p,p.x+dx/n,p.y);
      if(dy)step(p,p.x,p.y+dy/n);
    }
  }
  function roomAt({level,x,y}){
    return roomLists[level].find(({rect:[a,b,c,d],outline})=>{
      if(!outline)return a<x&&x<c&&b<y&&y<d;
      // A horizontal ray crosses an odd number of sides inside an L-shaped room.
      let hit=false;
      for(let i=0,j=outline.length-1;i<outline.length;j=i++){
        const [u,v]=outline[i],[s,t]=outline[j];
        if((v>y)!==(t>y)&&x<u+(y-v)*(s-u)/(t-v))hit=!hit;
      }
      return hit;
    });
  }
  function describe(p){
    if(inStair(p.x,p.y))return 'Staircase';
    if (p.level===0) {
      const {x,y}=p;
      const room=courts&&roomAt(p);
      if(room)return room.name;
      if (x>=street) return 'East lane';
      if (x>=site.landing[0] && Math.abs(y-site.entryAxis)<1.25) return 'Entrance';
      if (site.driveApron) {
        if(inside(x,y,site.driveApron))return 'Carport';
        if(y>=site.tank[1]&&y<=site.tank[3]&&x<site.tank[2]+1.2)return 'Tank access';
        if(y>=site.pondGuard[1]-.9)return x<6.5?'Chicken run':'Pond garden';
        if(!onPlate(x,y))return 'Garden';
        return 'Passage';
      }
      if (y>23) return x<6.5?'Chicken run':'Pond garden';
      if (y>=15 && y<=21.45) return x<4?'Tank access':'Carport';
      if (y<0 || y>model.depth || x<0 || x>model.width) return 'Garden';
    }
    return roomAt(p)?.name||(p.level===2?'Terrace':'Passage');
  }
  function map(p,canvas){
    const ctx=canvas.getContext('2d'),side=canvas.width;
    if (p.level===0 && (!onPlate(p.x,p.y)||(extensions.length&&p.x>site.landing[2]&&p.y>site.landing[1]&&p.y<site.landing[3]))) {
      const scale=side/44;
      ctx.resetTransform();
      ctx.clearRect(0,0,side,side);
      ctx.setTransform(scale,0,0,scale,side*.34,scale*6.35);
      ctx.beginPath();for(const [x,y] of ring) ctx.lineTo(x,y);
      ctx.closePath();ctx.fillStyle='#d7e3cb';ctx.fill();ctx.strokeStyle='#224638';ctx.lineWidth=.26;ctx.stroke();
      ctx.fillStyle='#d1cbbb';ctx.fillRect(street,-6,3.6,32);
      for(const [[x,y,u,v],colour] of siteBlocks){
        ctx.fillStyle=colour;ctx.fillRect(x,y,u-x,v-y);
      }
      ctx.translate(p.x,p.y);ctx.rotate(-p.yaw);ctx.fillStyle='#a93d20';ctx.strokeStyle='#fff';ctx.lineWidth=.37;
      ctx.beginPath();ctx.moveTo(0,2.25);ctx.lineTo(-1.31,-1.29);ctx.lineTo(0,-.62);ctx.lineTo(1.31,-1.29);ctx.closePath();ctx.fill();ctx.stroke();
      return;
    }
    const scale=side/Math.max(model.width+2,model.depth-north+(courts?4:2.5));
    ctx.resetTransform();
    ctx.clearRect(0,0,side,side);
    ctx.setTransform(scale,0,0,scale,extensions.length?(side-model.width*scale)/2:scale,scale*(1.88-north));
    const room=p.preset?.room||roomAt(p),slab=(box,color)=>{
      const [a,b,c,d]=box;ctx.fillStyle=color;ctx.fillRect(a,b,c-a,d-b);
    };
    for(const box of footprint)slab(box,'#dddcd0');
    if(p.level===1)for(const box of site.balconies||[])slab(box,'#eee9dc');
    if(room?.outline){
      ctx.beginPath();
      for(const [x,y] of room.outline)ctx.lineTo(x,y);
      ctx.closePath();ctx.fillStyle='#c5d0ba';ctx.fill();
    }else if(room)slab(room.rect,'#c5d0ba');
    ctx.strokeStyle='#848d7f';ctx.lineWidth=.09;
    if(!extensions.length)ctx.strokeRect(0,0,model.width,model.depth);
    if(p.level===2)for(const edge of roofEdges)slab(edge,'#848d7f');
    for(let j=0;j<=st.treads;j++){
      const pos=start+j*st.run/st.treads;
      if(st.alongX)ctx.strokeRect(pos,left,.012,st.width);
      else ctx.strokeRect(left,pos,st.width,.012);
    }
    for(const rect of walls[p.level])slab(rect,'#2b4239');
    const px=clamp(p.x,-.44,model.width+.65),py=clamp(p.y,north-1.25,model.depth+(courts?1.65:.44));
    ctx.save();ctx.translate(px,py);ctx.rotate(-p.yaw);
    ctx.beginPath();ctx.moveTo(0,0);ctx.arc(0,0,2.45,.87,2.27);ctx.closePath();ctx.fillStyle='#b04b2742';ctx.fill();
    ctx.beginPath();ctx.moveTo(0,1.14);ctx.lineTo(-.55,-.48);ctx.lineTo(0,-.27);ctx.lineTo(.55,-.48);ctx.closePath();
    ctx.fillStyle='#ae4321';ctx.strokeStyle='white';ctx.lineWidth=.145;ctx.stroke();ctx.fill();ctx.restore();
  }
  // Include all named spaces even if the curated camera tour omits a small room.
  const places=model.views.map(view=>({...view,room:model.rooms.find(r=>r.level===view.level&&(r.name===view.name||r.name==='Open terrace'&&view.name==='Terrace'))}));
  for(const room of model.rooms){
    if(places.some(v=>v.room===room))continue;
    const {name,level,rect:[a,b,c,d]}=room,z=model.heights[level];
    let eye=[a+.36,b+.37,z+1.58],target=[c-.36,d-.37,z+.97];
    if(name.includes('balcony')){eye=[c-.36,(b+d)/2,z+1.58];target=[a-.4,(b+d)/2,z+1.25];}
    if(name==='Stair pavilion'){eye=[6.58,6.88,z+1.58];target=[6.51,4.4,z-.1];}
    if(name==='Common bath'||name==='Utility'){eye=[c-.38,b+.52,z+1.58];target=[a+.24,d-.45,z+.9];}
    if(name==='Roof garden'){eye=[8.02,6.99,z+1.58];target=[10.25,1.3,z+1.1];}
    if(name==='Bath 4'){eye=[a+.4,d-.38,z+1.58];target=[c-.25,b+.37,z+.98];}
    places.push({level,name,eye,target,room});
  }
  if(courts)return {places,move,clear,describe,map,walls,grade};
  // Aim across the beds from the window side so the headboards and artwork
  // read together on narrow phone screens.
  for(const v of places){
    const z=model.heights[v.level];
    if(v.name==='Bedroom 1'){
      v.eye=[11.16,3.63,z+1.58];v.target=[8.08,1.91,z+1.03];
    }
    if(v.name==='Bedroom 2'){
      v.eye=[.65,3.48,z+1.58];v.target=[3.68,1.83,z+1.03];
    }
    if(v.name==='Kitchen'){v.eye=[5.32,7.57,z+1.58];v.target=[2.63,10.09,z+1.12];}
    if(v.name==='Terrace'){v.eye=[4.01,10.62,z+1.58];v.target=[2.03,4.03,z+1.14];}
    if(v.name==='Sky lounge'){v.eye=[3.55,6.16,8.18];v.target=[1.89,2.86,7.79];}
    if(v.name==='Bath 1'||v.name==='Bath 3'){v.eye=[11.06,4.61,z+1.58];v.target=[10.48,5.9,z+.96];}
    if(v.name==='Bath 2'){v.eye=[.79,4.56,z+1.58];v.target=[1.29,5.96,z+.99];}
    if(v.name==='Bath 4'){v.eye=[9.89,7.89,z+1.58];v.target=[10.55,6.3,z+.99];}
    if(v.name==='Orchard view'){v.eye=[9.98,10.9,4.85];v.target=[1.05,21.85,2.1];}
    if(v.name==='Music nook'){v.eye=[5.84,.55,1.58];v.target=[5.83,1.89,.94];}
    if(v.name==='Pond court'){v.eye=[6.22,22.0,1.13];v.target=[5.93,27.8,-.28];}
    if(v.name==='Chicken run'){v.eye=[3.26,24.57,1.13];v.target=[3.38,27.56,-.15];}
    if(v.name==='Garden seat'){v.eye=[8.93,8.22,1.58];v.target=[10.58,9.59,1.01];}
    if(v.name==='Window nook'){v.eye=[4.2,1.10,1.58];v.target=[6.32,1.33,.97];}
  }
  return {places,move,clear,describe,map,walls,grade};
}
