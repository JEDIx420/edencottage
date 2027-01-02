import {readFileSync, mkdirSync, writeFileSync} from 'node:fs';

// The figure is diagrammatic. Wall cuts, opening centres and storage runs use
// the working geometry and the accepted cupboard footprints respectively.
export function buildAirflow(scene,baseline){
  const {west,depth,run,height}=scene.ventilation;
  const wardrobes=baseline.objects.filter(o=>o.name==='Wardrobe').map(({center:[x,y,z],size:[w,d,h]})=>({
    x:x-w/2,y:y-d/2,w,d,level:z>baseline.heights[1]?1:0,length:Math.max(w,d),h
  }));
  const total=run*depth*height;
  if(Math.abs(wardrobes.reduce((n,o)=>n+o.w*o.d*o.h,0)-total)>.0001)throw Error('Check V04 wardrobe volumes');
  const mm=m=>Math.round(1000*m);
  const bedrooms=west.map(v=>{
    const room=scene.rooms.find(r=>r.name===v.name);
    const cupboard=wardrobes.find(o=>o.level===v.level&&(!v.level||Math.abs(o.y-room.rect[1])<.01));
    const span=v.end-v.start,rise=v.head-v.sill;
    return {...v,span,rise,loss:v.level?span*rise*depth:0,length:cupboard.length};
  });
  const lost=bedrooms.reduce((n,v)=>n+v.loss,0);
  const descriptions=bedrooms.map(v=>v.level?
    'Use a sealed '+mm(v.span)+' × '+mm(v.rise)+' mm passage through the top cupboards, '+v.sill.toFixed(2)+'–'+v.head.toFixed(2)+' m above the floor. Pair the west louvres with the '+(v.name==='Master bedroom'?'north balcony slider.':'opening upper section of the south bay.') :
    'Add a '+mm(v.span)+' × '+mm(v.rise)+' mm adjustable west louvre beside the wardrobe. Its sill is '+v.sill.toFixed(2)+' m above the floor. Open the upper section of the north bay above the window seat.');
  // name, short label, destination, first and second faces, label anchor, note
  const rooms=[
    ['Bedroom 1','Bedroom 1','bedroom-1','WN',2.92,3.03,descriptions[0]],
    ['Living','Living','living','NE',9.15,3.81,'Pair the north courtyard slider with a secure opening upper light in the east window. Keep the curtain stack clear of the opening.'],
    ['Kitchen','Kitchen','kitchen','WS',2.54,9.54,'Fit a secure opening upper light in the west window and open the south window. Keep separate cooking extraction to outdoors.'],
    ['Dining','Dining','dining','ES',6.83,9.57,'Pair a secure opening upper light on the east with the south courtyard slider. Test the effect of the courtyard screen and canopy.'],
    ['Master bedroom','Master','master-storage','WN',3.59,1.98,descriptions[1]],
    ['Family lounge','Lounge','family-lounge','NE',8.29,3.62,'Open the guarded east slider and a secure upper light in the north window. Keep the east guard in place and check the clear opening.'],
    ['Bedroom 3','Bedroom 3','bedroom-3','WS',3.36,9.19,descriptions[2]],
    ['Office / theatre','Office','office-theatre','ES',9.88,6.48,'Pair the south balcony slider with a secure upper light in the east window. Keep the blackout blind clear and check noise during calls.']
  ].map(([name,label,id,faces,x,y,text])=>{
    const {level,rect}=scene.rooms.find(r=>r.name===name);
    const v=bedrooms.find(b=>b.name===name);
    return {name,label,id,faces,x,y,text,level,rect,storage:v?
      v.length.toFixed(2)+' m hanging run kept · '+(v.loss?v.loss.toFixed(4)+' m³ less overhead space':'No cupboard loss'):
      'Use existing openings · No cupboard loss'};
  });
  const p=m=>Math.round(m*4000)/100;
  const rect=(x,y,w,d,c)=>'<rect class="'+c+'" x="'+p(x)+'" y="'+p(y)+'" width="'+p(w)+'" height="'+p(d)+'"/>';
  function draw(level){
    const line=(x,y,a,b,c,width)=>'<line class="'+c+'" x1="'+p(x)+'" y1="'+p(y)+'" x2="'+p(a)+'" y2="'+p(b)+'" stroke-width="'+p(width)+'"/>';
    const subset=rooms.filter(r=>r.level===level);
    let markup='',labels='',paths='';
    const cuts=[];
    for(const w of scene.walls.filter(w=>w.level===level)){
      const [x,y]=w.a,[a,b]=w.b,vertical=x===a;
      markup+=line(x,y,a,b,'wall',w.t);
      for(const o of w.openings){
        const X=x+(vertical?0:o.start),Y=y+(vertical?o.start:0);
        const A=X+(vertical?0:o.w),B=Y+(vertical?o.w:0);
        markup+=line(X,Y,A,B,'cut',w.t+.01);
        if(o.kind==='door')continue;
        markup+=line(X,Y,A,B,'glass',.065);
        const face=vertical?(x<.3?'W':x>11.5?'E':''):(y<.3?'N':y>12.2?'S':'');
        if(face)cuts.push({face,X,Y,A,B,kind:o.kind,x:(X+A)/2,y:(Y+B)/2});
      }
    }
    for(const {center:[x,y,z],size:[w,d],name} of scene.objects.filter(o=>o.center&&o.size)){
      if(z<scene.heights[level]||z>=scene.heights[level+1]||
        !['Bed','Stair tread','Study desk','Work desk','Sofa','Dining table','Kitchen counter'].includes(name))continue;
      if(w*d>.15)markup+=rect(x-w/2,y-d/2,w,d,'furniture');
    }
    for(const o of wardrobes.filter(o=>o.level===level))markup+=rect(o.x,o.y,o.w,o.d,'cabinet');
    for(const v of bedrooms.filter(v=>v.level===level&&v.level))markup+=rect(.2,v.start,depth,v.span,'sleeve');
    for(const r of subset){
      const [left,top,right,bottom]=r.rect;
      const [one,two]=Array.from(r.faces,face=>{
        // Use the office upper light, and the lounge's main north glazing.
        const c=cuts.find(o=>o.face===face&&
          !(r.id==='office-theatre'&&face==='E'&&o.kind!=='window')&&
          !(r.id==='family-lounge'&&face==='N'&&o.x<7)&&
          ('WE'.includes(face)?o.y>top&&o.y<bottom:o.x>left&&o.x<right));
        if(!c)throw Error('Missing '+face+' opening for '+r.name);
        return c;
      });
      // Keep the schematic curve clear of the WC in the southeast corner.
      const midX=r.id==='office-theatre'?9.03:r.id==='dining'?7.24:(one.x+two.x)/2;
      const midY=r.id==='office-theatre'?9.4:r.id==='dining'?9.48:(one.y+two.y)/2;
      const end=o=>[p(o.x+({W:-.71,E:.71}[o.face]||0)),p(o.y+({N:-.71,S:.71}[o.face]||0))].join(' ');
      const ctrl=o=>['WE'.includes(o.face)?p(midX):p(o.x),'NS'.includes(o.face)?p(midY):p(o.y)].join(' ');
      const d='M'+end(one)+' C'+ctrl(one)+' '+ctrl(two)+' '+end(two);
      const rev='M'+end(two)+' C'+ctrl(two)+' '+ctrl(one)+' '+end(one);
      paths+='<g data-route="'+r.id+'">'+[one,two].map(o=>line(o.X,o.Y,o.A,o.B,'pair',.16)).join('')+
        '<path class="air" d="'+d+'"/><path class="air reverse" d="'+rev+'"/></g>';
      const width=r.label.length*9+26;
      labels+='<g data-id="'+r.id+'">'+rect(left,top,right-left,bottom-top,'hit')+
        '<g transform="translate('+p(r.x)+' '+p(r.y)+')"><rect x="'+(-width/2)+'" y="-16" width="'+width+'" height="32" rx="16"/><text y="6">'+r.label+'</text></g></g>';
    }
    return '<g data-level="'+level+'">'+markup+paths+labels+'</g>';
  }
  const html=readFileSync('airflow.html','utf8')
    .replace('@@PLAN@@',()=>draw(0)+draw(1))
    .replace('@@ROOMS@@',()=>JSON.stringify(rooms))
    .replaceAll('@@BASE@@',baseline.revision).replaceAll('@@WORK@@',scene.revision)
    .replace('@@PCT@@',((total-lost)*100/total).toFixed(1))
    .replace('@@RUN@@',run.toFixed(2)).replace('@@TOTAL@@',total.toFixed(2)).replace('@@LOST@@',lost.toFixed(4))
    .replace('@@ROWS@@',bedrooms.map(v=>'<tr><th scope="row">'+v.name+'</th><td>'+v.length.toFixed(2)+' m</td><td>'+v.loss.toFixed(4)+' m³</td></tr>').join(''))
    .replace('@@FONT@@',readFileSync('node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2').toString('base64'))
    .replace('@@SERIF@@',readFileSync('node_modules/@fontsource/cormorant-garamond/files/cormorant-garamond-latin-600-normal.woff2').toString('base64'));
  const notices=['@fontsource-variable/manrope','@fontsource/cormorant-garamond'].map(p=>readFileSync('node_modules/'+p+'/LICENSE','utf8')).join('\n').replaceAll('--','- -').replace(/[ \t]+$/gm,'');
  mkdirSync('../docs/airflow',{recursive:true});
  writeFileSync('../docs/airflow/index.html',html+'\n<!--\n'+notices+'\n-->\n');
}
