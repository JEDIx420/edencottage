/* Plan coordinates are east and south in metres. A person is a disc swept
   against wall segments; door and sliding panel openings are omitted. */
export const levelNames=['Ground floor','First floor','Roof terrace'];
export const clamp=(x,min,max)=>Math.min(Math.max(x,min),max);
export function navigation(model){
  const walls=[[],[],[]],furniture=[[],[],[]],sliders=[],st=model.stair;
  const radius=.192,start=st.y+st.landing,end=start+st.run,left=st.x,right=left+st.width,mid=(left+right)/2;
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
  for(const o of model.objects){
    // Keep the lens outside tall cabinets, solid portal piers and shower screens.
    if(['Wardrobe','Fridge','Library','Portal pier','Shower screen','Pergola post','Carport post'].includes(o.name)){
      const [x,y]=o.center,[w,d]=o.size;
      furniture[o.level].push([x-w/2,y-d/2,x+w/2,y+d/2]);
    }
    if(o.category!=='window'||!o.center||/track|reveal|transom/i.test(o.name))continue;
    if(sliders.some(({level,x,y,horizontal,a,b})=>{
      if(o.level!==level)return false;
      const dx=o.center[0]-x,dy=o.center[1]-y,d=horizontal?dx:dy;
      return Math.abs(horizontal?dy:dx)<.09&&d>a&&d<b;
    }))o.category='door';
  }
  for(let l=0;l<3;l++){
    // Both sides of the opening are guarded, including the double-height foyer.
    for(const x of [left,right])rect(l,x-.02,l===1?.15:st.y,x+.02,end);
    if(l===2)rect(l,left,end-.02,mid,end+.03);
  }
  const inStair=(x,y)=>x>left&&x<right&&y>st.y&&y<end;
  function clear(x,y,l){
    if(l===2&&(x<.29||x>model.width-.29||y<.29||y>model.depth-.29))return false;
    if(l===1&&(x<.22||x>model.width-.22||y>model.depth-.28||y<(x<4.34?-1.07:.17)))return false;
    if(l===1&&x>left&&x<right&&y<st.y)return false;
    if(l===0&&(x<-1.24||x>model.width+2.65||y<-3.23||y>model.depth+8))return false;
    for(const [a,b,c,d] of [...walls[l],...furniture[l]]){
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
      if(p.y<end)return;
      storey=x<mid?l:l-1;
      if(storey<0||storey>=2)return;
    }
    if(now){
      const t=clamp((end-y)/st.run,0,1);
      const fraction=x<mid?.5*t:1-.5*t;
      floor=model.heights[storey]+fraction*(model.heights[storey+1]-model.heights[storey]);
      l=storey+Number(fraction>.5);
      if(y>start-radius&&Math.abs(x-mid)<radius+.06)return;
    }else if(was){
      if(y<end)return;
      l=storey+Number(x>mid);
      floor=model.heights[l];
      storey=null;
    }else if(l===0){
      const outside=Math.max(-x,x-model.width,-y-1.45,y-model.depth-1.2,0);
      floor-=Math.min(.48,outside*.47);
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
    const rooms=model.rooms.filter(r=>r.level===level).sort((a,b)=>a.area-b.area);
    return rooms.find(({rect:[a,b,c,d]})=>a<x&&x<c&&b<y&&y<d);
  }
  function describe(p){
    if(inStair(p.x,p.y))return 'Staircase';
    return roomAt(p)?.name||(p.level===0&&p.y<0?'Entry court':p.level===0&&p.y>model.depth?'Garden':p.level===2?'Terrace':'Passage');
  }
  function map(p,canvas){
    const ctx=canvas.getContext('2d'),side=canvas.width;
    const scale=side/Math.max(model.width+2,model.depth+2.5);
    ctx.setTransform(scale,0,0,scale,scale,scale*1.88);
    ctx.clearRect(-1,-2,20,20);
    const room=p.preset?.room||roomAt(p),slab=(box,color)=>{
      const [a,b,c,d]=box;ctx.fillStyle=color;ctx.fillRect(a,b,c-a,d-b);
    };
    slab([0,0,model.width,model.depth],'#dddcd0');
    if(room)slab(room.rect,'#c5d0ba');
    ctx.strokeStyle='#848d7f';ctx.lineWidth=.09;
    ctx.strokeRect(0,0,model.width,model.depth);
    for(let j=0;j<=st.treads;j++)ctx.strokeRect(left,start+j*st.run/st.treads,st.width,.012);
    for(const rect of walls[p.level])slab(rect,'#2b4239');
    const px=clamp(p.x,-.44,model.width+.65),py=clamp(p.y,-1.25,model.depth+.44);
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
    if(name==='Foyer'){eye=[5.76,.46,1.58];target=[3.86,1.88,1.3];}
    if(name==='Common bath'||name==='Utility'){eye=[c-.38,b+.52,z+1.58];target=[a+.24,d-.45,z+.9];}
    if(name==='Roof garden'){eye=[8.18,6.64,z+1.58];target=[10.25,1.3,z+1.1];}
    if(name==='Bath 4'){eye=[a+.4,d-.38,z+1.58];target=[c-.25,b+.37,z+.98];}
    places.push({level,name,eye,target,room});
  }
  // Aim across the beds from the window side so the headboards and artwork
  // read together on narrow phone screens.
  for(const v of places){
    const z=model.heights[v.level];
    if(['Bedroom 1','Bedroom 3'].includes(v.name)){
      v.eye=[11.16,3.63,z+1.58];v.target=[8.08,1.91,z+1.03];
    }
    if(v.name==='Bedroom 2'){
      v.eye=[.65,3.48,z+1.58];v.target=[3.68,1.83,z+1.03];
    }
    if(v.name==='Kitchen'){v.eye=[5.32,7.57,z+1.58];v.target=[2.63,10.09,z+1.12];}
    if(v.name==='Front door'){
      v.eye=[5.98,-1.5,1.58];v.target=[4.06,1.78,1.3];
    }
    if(v.name==='Terrace'){v.eye=[4.01,10.62,z+1.58];v.target=[2.03,4.03,z+1.14];}
    if(v.name==='Sky lounge'){v.eye=[3.55,6.16,8.18];v.target=[1.89,2.86,7.79];}
    if(v.name==='Bath 1'||v.name==='Bath 3'){v.eye=[11.06,4.61,z+1.58];v.target=[10.48,5.9,z+.96];}
    if(v.name==='Bath 2'){v.eye=[.79,4.56,z+1.58];v.target=[1.29,5.96,z+.99];}
    if(v.name==='Bath 4'){v.eye=[9.89,7.89,z+1.58];v.target=[10.55,6.3,z+.99];}
    if(v.name==='Office / theatre'){v.eye=[11.16,8.51,z+1.58];v.target=[8.04,9.95,z+1.17];}
  }
  return {places,move,clear,describe,map,walls};
}
