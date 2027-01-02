import {readFileSync, mkdirSync, writeFileSync} from 'node:fs';

// Place the room name near its plan label, keeping the entire tag away from
// the airflow curve and the returns in a stepped room.
function tagPosition(room,width,points){
  const [left,top,right,bottom]=room.rect,half=width/80;
  function inside(x,y){
    if(!room.outline)return true;
    let hit=false,prev=room.outline.at(-1);
    for(const curr of room.outline){
      if((prev[1]>y)!==(curr[1]>y)&&x<(prev[0]-curr[0])*(y-curr[1])/(prev[1]-curr[1])+curr[0])hit=!hit;
      prev=curr;
    }
    return hit;
  }
  let pos=room.label,score=Infinity;
  for(let x=left+half+.12;x<=right-half-.12;x+=.1){
    for(let y=top+.53;y<=bottom-.52;y+=.1){
      if(![x-half,x,x+half].every(u=>inside(u,y-.4)&&inside(u,y+.4)))continue;
      const gap=Math.min(...points.map(([a,b])=>Math.max(Math.abs(x-a)-half,Math.abs(y-b)-.4)));
      const cost=Math.hypot(x-room.label[0],y-room.label[1])+25*Math.max(0,.25-gap);
      if(cost<score){score=cost;pos=[x,y];}
    }
  }
  return pos;
}

// All lengths are in metres, with +Y pointing south. The curves describe
// potential opening pairs only. The plan and cupboard volumes use the model.
export function buildAirflow(scene,baseline){
  const {west,depth,run,height}=scene.ventilation;
  const wardrobeParts=model=>model.objects.filter(o=>o.name==='Wardrobe'||o.name==='Loft carcass');
  const volume=model=>wardrobeParts(model).reduce((v,{size:[x,y,z]})=>v+x*y*z,0);
  const before=volume(baseline),after=volume(scene);
  const wardrobes=scene.objects.filter(o=>o.name==='Wardrobe').map(({level,center:[x,y],size:[w,d]})=>({
    x:x-w/2,y:y-d/2,w,d,level,length:Math.max(w,d)
  }));
  const mm=m=>Math.round(1000*m);
  const bedrooms=west.map(v=>{
    const cupboard=wardrobes.find(o=>o.level===v.level&&(!v.level||(o.y<=v.start&&v.end<=o.y+o.d)));
    const span=v.end-v.start,rise=v.head-v.sill;
    return {...v,span,rise,loss:v.level?span*rise*depth:0,length:cupboard.length,cupboard};
  });
  const lost=bedrooms.reduce((n,v)=>n+v.loss,0);
  const originalSouth=baseline.rooms.find(r=>r.name==='Bedroom 3');
  const oldCabinet=baseline.objects.find(o=>o.name==='Wardrobe'&&o.level===originalSouth.level&&
    Math.abs(o.center[1]-o.size[1]/2-originalSouth.rect[1])<.01);
  const runGain=bedrooms.find(v=>v.name==='Bedroom 3').length-oldCabinet.size[1];
  if(Math.abs(bedrooms.reduce((n,o)=>n+o.length,0)-run)>.0001||
    Math.abs(run*depth*height-lost-after)>.0002)throw Error('Check wardrobe sizes against the proposed air passages');
  const descriptions=bedrooms.map(v=>v.level?
    'Line and seal a '+mm(v.span)+' × '+mm(v.rise)+' mm passage through the top cupboards, '+v.sill.toFixed(2)+'–'+v.head.toFixed(2)+' m above the floor. Pair the west louvres with the '+(v.name==='Master bedroom'?'north balcony slider.':'opening upper section of the south bay.') :
    'Add a '+mm(v.span)+' × '+mm(v.rise)+' mm adjustable west louvre beside the wardrobe. Its sill is '+v.sill.toFixed(2)+' m above the floor. Open the upper section of the north bay above the window seat.');
  // Opening types distinguish the active high lights from other panes on the same wall.
  const rooms=[
    ['Bedroom 1','Bedroom 1','bedroom-1','WN',['vent','light'],descriptions[0]],
    ['Living','Living','living','NE',['slider','light'],'Pair the north courtyard slider with a secure opening upper light in the east window. Keep the curtain stack clear of the opening.'],
    ['Kitchen','Kitchen','kitchen','WS',['light','window'],'Fit a secure opening upper light in the west window and open the south window. Keep separate cooking extraction to outdoors.'],
    ['Dining','Dining','dining','ES',['light','slider'],'Pair a secure opening upper light on the east with the south courtyard slider. Test the effect of the courtyard screen and canopy.'],
    ['Master bedroom','Master','master-storage','WN',['vent','slider'],descriptions[1]],
    ['Family lounge','Lounge','family-lounge','NE',['light','slider'],'Open the guarded east slider and a secure upper light in the north window. Keep the east guard in place and check the clear opening.'],
    ['Bedroom 3','Bedroom 3','bedroom-3','WS',['vent','light'],descriptions[2]],
    ['Office / theatre','Office','office-theatre','ES',['light','slider'],'Pair the south balcony slider with a secure upper light in the east window. Keep the blackout blind clear and check noise during calls.']
  ].map(([name,label,id,faces,types,text])=>{
    const {level,rect}=scene.rooms.find(r=>r.name===name);
    const v=bedrooms.find(b=>b.name===name);
    return {name,label,id,faces,types,text,level,rect,storage:v?
      v.length.toFixed(2)+' m wardrobe run · '+(v.loss?v.loss.toFixed(2)+' m³ for the air passage':'No cupboard loss'):
      'Both openings lead directly outdoors.'};
  });
  const p=m=>Math.round(m*4000)/100;
  const exterior=scene.walls.filter(w=>w.level<2&&w.mat==='plaster');
  const glassY=scene.objects.filter(o=>o.name==='Vent rail').map(o=>o.center[1]);
  const north=Math.min(...exterior.map(w=>w.a[1]-w.t/2),...glassY);
  const south=Math.max(scene.depth,...glassY);
  const viewBox=[-42,p(north)-44,p(scene.width)+84,p(south-north)+88].join(' ');
  const rect=(x,y,w,d,c)=>'<rect class="'+c+'" x="'+p(x)+'" y="'+p(y)+'" width="'+p(w)+'" height="'+p(d)+'"/>';
  function draw(level){
    const line=(x,y,a,b,c,width)=>'<line class="'+c+'" x1="'+p(x)+'" y1="'+p(y)+'" x2="'+p(a)+'" y2="'+p(b)+'" stroke-width="'+p(width)+'"/>';
    const subset=rooms.filter(r=>r.level===level);
    let markup='',labels='',paths='';
    const lights=scene.objects.filter(o=>o.name==='Vent rail'&&o.level===level);
    const cuts=[];
    for(const w of scene.walls.filter(w=>w.level===level)){
      const [x,y]=w.a,[a,b]=w.b,vertical=x===a;
      markup+=line(x,y,a,b,'wall',w.t);
      for(const o of w.openings){
        const X=x+(vertical?0:o.start),Y=y+(vertical?o.start:0);
        const A=X+(vertical?0:o.w),B=Y+(vertical?o.w:0);
        markup+=line(X,Y,A,B,'cut',w.t+.01);
        if(!['slider','window'].includes(o.kind))continue;
        const cx=(X+A)/2,cy=(Y+B)/2;
        // The upper panes can sit beyond the wall cut in a window-seat bay.
        const tolerance=!vertical&&o.sill===.57 ? .62 : .001;
        const light=lights.find(({center:[u,v]})=>Math.abs(cx-u)<.001&&Math.abs(cy-v)<tolerance);
        const outerY=light&&!vertical?light.center[1]:cy;
        if(Math.abs(outerY-cy)>.001){
          for(const u of [X,A])markup+=line(u,cy,u,outerY,'wall',.1);
        }
        const span={X,Y:vertical?Y:outerY,A,B:vertical?B:outerY};
        markup+=line(span.X,span.Y,span.A,span.B,'glass',.065);
        if(w.mat!=='plaster')continue;
        const face=vertical?(x<scene.width/2?'W':'E'):(y<scene.depth/2?'N':'S');
        const kind=o.air?'vent':light?'light':o.kind;
        cuts.push({face,...span,kind,x:cx,y:outerY});
      }
    }
    for(const {center:[x,y,z],size:[w,d],name} of scene.objects.filter(o=>o.center&&o.size)){
      if(z<scene.heights[level]||z>=scene.heights[level+1]||
        !['Bed','Stair tread','Study desk','Work desk','Sofa','Dining table','Kitchen counter'].includes(name))continue;
      if(w*d>.15)markup+=rect(x-w/2,y-d/2,w,d,'furniture');
    }
    for(const o of wardrobes.filter(o=>o.level===level))markup+=rect(o.x,o.y,o.w,o.d,'cabinet');
    for(const v of bedrooms.filter(v=>v.level===level&&v.level))markup+=rect(v.cupboard.x,v.start,depth,v.span,'sleeve');
    for(const r of subset){
      const [left,top,right,bottom]=r.rect;
      const [one,two]=Array.from(r.faces,(face,i)=>{
        const candidates=cuts.filter(o=>o.face===face&&o.kind===r.types[i]&&
          ('WE'.includes(face)?o.y>top&&o.y<bottom:o.x>left&&o.x<right));
        if(candidates.length!==1)throw Error('Expected one '+face+' '+r.types[i]+' for '+r.name+', got '+candidates.length);
        return candidates[0];
      });
      // Enter and leave at the centre of each opening. The two legs bend
      // inside the room so the southeast path clears the WC partition.
      const side='WE'.includes(one.face)?one:two,other=one===side?two:one;
      const k=r.faces==='ES' ? .88 : .56;
      const ctrl=o=>[o.x+(other.x-o.x)*k,o.y+(side.y-o.y)*k];
      const end=(o,offset)=>[p(o.x+({W:-offset,E:offset}[o.face]||0)),p(o.y+({N:-offset,S:offset}[o.face]||0))].join(' ');
      const curve=(a,b)=>'M'+end(a,.71)+' L'+end(a,0)+' C'+[...ctrl(a).map(p),...ctrl(b).map(p),end(b,0)].join(' ')+' L'+end(b,.71);
      paths+='<g data-route="'+r.id+'">'+[one,two].map(o=>line(o.X,o.Y,o.A,o.B,'pair',.16)).join('')+
        '<path class="air" d="'+curve(one,two)+'"/><path class="air reverse" d="'+curve(two,one)+'"/></g>';
      const width=r.id==='office-theatre'?70:r.label.length*9+26;
      const room=scene.rooms.find(o=>o.name===r.name);
      const samples=Array.from({length:41},(_,i)=>{
        const t=i/40,u=1-t;
        return ['x','y'].map((axis,j)=>u**3*one[axis]+3*u*u*t*ctrl(one)[j]+3*u*t*t*ctrl(two)[j]+t**3*two[axis]);
      });
      const [x,y]=tagPosition(room,width,samples);
      const hit=room.outline?'<polygon class="hit" points="'+room.outline.map(v=>v.map(p).join(',')).join(' ')+'"/>':
        rect(left,top,right-left,bottom-top,'hit');
      labels+='<g data-id="'+r.id+'">'+hit+
        '<g transform="translate('+p(x)+' '+p(y)+')"><rect x="'+(-width/2)+'" y="-16" width="'+width+'" height="32" rx="16"/><text y="6">'+r.label+'</text></g></g>';
    }
    return '<g data-level="'+level+'">'+markup+paths+labels+'</g>';
  }
  const html=readFileSync('airflow.html','utf8')
    .replace('@@VIEWBOX@@',viewBox)
    .replace('@@COMPASS@@',p(scene.width)+21+' '+(p(north)-17))
    .replace('@@PLAN@@',()=>draw(0)+draw(1))
    .replace('@@ROOMS@@',()=>JSON.stringify(rooms))
    .replaceAll('@@BASE@@',baseline.revision).replaceAll('@@WORK@@',scene.revision)
    .replace('@@PCT@@',(Math.abs(after-before)*100/before).toFixed(1))
    .replace('@@CHANGE@@',after>=before?'more':'less')
    .replace('@@RUN_NOTE@@',runGain>.005?'Bedroom 3 adds '+runGain.toFixed(2)+' m of west-wall cupboards. ':'')
    .replace('@@RUN@@',run.toFixed(2)).replace('@@BEFORE@@',before.toFixed(2)).replace('@@AFTER@@',after.toFixed(2)).replace('@@LOST@@',lost.toFixed(2))
    .replace('@@ROWS@@',bedrooms.map(v=>'<tr><th scope="row">'+v.name+'</th><td>'+v.length.toFixed(2)+' m</td><td>'+v.loss.toFixed(2)+' m³</td></tr>').join(''))
    .replace('@@FONT@@',readFileSync('node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2').toString('base64'))
    .replace('@@SERIF@@',readFileSync('node_modules/@fontsource/cormorant-garamond/files/cormorant-garamond-latin-600-normal.woff2').toString('base64'));
  const notices=['@fontsource-variable/manrope','@fontsource/cormorant-garamond'].map(p=>readFileSync('node_modules/'+p+'/LICENSE','utf8')).join('\n').replaceAll('--','- -').replace(/[ \t]+$/gm,'');
  mkdirSync('../docs/airflow',{recursive:true});
  writeFileSync('../docs/airflow/index.html',html+'\n<!--\n'+notices+'\n-->\n');
}
