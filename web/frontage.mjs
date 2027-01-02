import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {walkSlug} from './navigation.js';

const foot=.3048;
const fixed=n=>n.toFixed(2);
const feet=m=>{
  const inches=Math.round(m/foot*12);
  return Math.floor(inches/12)+'′ '+(inches%12)+'″';
};
const round=n=>Math.round(n*100000)/100000;
const bounds=({center:[x,y],size:[w,d]})=>[x-w/2,y-d/2,x+w/2,y+d/2].map(round);
const centre=([x,y,u,v])=>[(x+u)/2,(y+v)/2];
const escape=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');

// Snap the slab and bay edges to the precision of the model. Trace the exposed
// edges of occupied grid cells, so a recessed entry or a stepped wing is visible.
function envelope(rects){
  const axis=i=>[...new Set(rects.flatMap(r=>[r[i],r[i+2]]))].sort((a,b)=>a-b);
  const xs=axis(0),ys=axis(1);
  const full=xs.slice(1).map((u,i)=>ys.slice(1).map((v,j)=>
    rects.some(([x,y,a,b])=>x<=xs[i]&&u<=a&&y<=ys[j]&&v<=b)));
  let area=0,edge='';
  full.forEach((col,i)=>col.forEach((occupied,j)=>{
    if(!occupied)return;
    const x=xs[i],u=xs[i+1],y=ys[j],v=ys[j+1];
    area+=(u-x)*(v-y);
    if(!full[i-1]?.[j])edge+='M'+x+' '+y+'V'+v;
    if(!full[i+1]?.[j])edge+='M'+u+' '+y+'V'+v;
    if(!col[j-1])edge+='M'+x+' '+y+'H'+u;
    if(!col[j+1])edge+='M'+x+' '+v+'H'+u;
  }));
  return {area,edge};
}

function measure(s){
  const byName=n=>s.objects.filter(o=>o.name===n);
  const ground=n=>byName(n).filter(o=>o.level===0).map(bounds);
  const slabs=ground('Floor slab'),floor=[...slabs,...ground('Bay box')];
  const outline=envelope(floor);
  if(Math.abs(outline.area-s.areas.ground)>.01)throw Error('Check '+s.revision+' ground slab and bay area.');
  const [[x,y],[east,ny],[e,sy],[u,v]]=s.plot;
  if(Math.abs(east-e)>.001||Math.abs(Math.max(...slabs.map(r=>r[2]))-s.width)>.001)
    throw Error('Check the lane and east face before measuring the frontage.');
  const west=Math.min(...slabs.flatMap(([a,b,c,d])=>[[a,b],[a,d]]).map(([a,b])=>
    ((a-x)*(v-y)-(b-y)*(u-x))/Math.hypot(v-y,u-x)));
  const treads=ground('Porch tread'),last=Math.max(...treads.map(t=>t[2]));
  const gate=Math.min(...byName('Pedestrian gate').map(o=>bounds(o)[0]));
  const door=byName('Door leaf').find(o=>o.level===0&&s.portals[o.hinge]?.name==='Front door')
    ||byName('Door leaf').find(o=>o.level===0&&Math.abs(o.center[1]-s.site.entryAxis)<.03&&o.center[0]>s.width/2);
  const entrance=bounds(door);
  const yard=east-s.width,walk=gate-last;
  if(!(walk>0&&west>0&&yard>0))throw Error('Review site distances.');
  return {s,byName,outline,floor,east,ny,sy,west,gate,last,entrance,treads,yard,walk,threshold:gate-entrance[2]};
}

// SVG user units are metres on both axes. The two revisions always share the
// same north-up camera and scale, including in the enlarged entrance detail.
const rect=([x,y,u,v],c)=>'<rect class="'+c+'" x="'+x+'" y="'+y+'" width="'+round(u-x)+'" height="'+round(v-y)+'"/>';
const stroke=(x,y,u,v,c)=>'<path class="'+c+'" d="M'+x+' '+y+'L'+u+' '+v+'"/>';
const label=(x,y,str,c='',rot=0)=>'<text transform="translate('+x+' '+y+') rotate('+rot+')" class="'+c+'">'+str+'</text>';
function dim(x,u,y,t){
  return stroke(x,y,u,y,'dim')+stroke(x-.08,y+.12,x+.08,y-.12,'dim')+
    stroke(u-.08,y+.12,u+.08,y-.12,'dim')+label((x+u)/2,y-.28,t,'measure');
}

function drawing(m,other,detail){
  const {s,byName,floor,outline,ny,sy,east,gate,last,entrance,treads,yard,walk}=m;
  const [a,b,c,d]=s.plot,w=s.width;
  const lane=s.road[1][0],laneMid=(east+lane)/2;
  const gateY=(s.site.walkGate[0]+s.site.walkGate[1])/2;
  const objects=(name,cls)=>byName(name).map(o=>rect(bounds(o),cls)).join('');
  const along=(p,q,h)=>{
    const [x,y]=p,[u,v]=q;
    const angle=Math.atan2(v-y,u-x);
    return label((x+u)/2+Math.sin(angle)*h,(y+v)/2-Math.cos(angle)*h,
      Math.hypot(v-y,u-x).toFixed(1)+' m','side',angle*180/Math.PI);
  };
  let svg='<polygon points="'+s.plot.join(' ')+'" class="land"/>'+
    rect([east,ny-1,lane,sy],'road')+stroke(laneMid,ny-.9,laneMid,sy-.1,'lane-dash')+
    rect([w,Math.min(...floor.map(r=>r[1])),east,Math.max(...floor.map(r=>r[3]))],'front');
  // Use the scene's paving, decks and plant centres. Canopy sizes are symbolic.
  svg+=objects('Garden path','path')+objects('Garden flag','paver')+
    objects('Side path','path')+objects('Stepping stone','paver')+
    objects('Garden flags','paver')+objects('Court link','paver')+
    objects('Arrival planter','planter')+objects('Arrival bench','bench')+
    objects('Court foundation','patio')+objects('Court slab','patio')+
    objects('Utility tread','paver')+objects('Garden tread','paver')+
    objects('Drive apron','path')+objects('Tank service pad','patio')+
    objects('Carport roof','car')+objects('Chicken run','pen')+objects('Coop roof','coop')+
    objects('Pond','water');
  for(const {x,y,h,z,kind} of s.plants){
    if(z>.28||x>east||y>sy+9||h<.45)continue;
    const r=kind==='palm'?.67:Math.min(.29,.14*h);
    svg+='<circle cx="'+x+'" cy="'+y+'" r="'+round(r)+'" class="leaf"/>';
  }
  svg+=objects('Entry path','path')+objects('Approach stone','paver')+
    treads.map((t,i)=>rect(t,i?'tread':'porch')).join('');
  svg+=floor.map(r=>rect(r,'house')).join('')+'<path d="'+outline.edge+'" class="edge"/>';
  svg+=stroke(east,ny,east,sy,'limit')+objects('Gate pier','wall')+
    byName('Compound wall').filter(o=>Math.abs(o.angle-90)<.01).map(o=>{
      const [x,y]=o.center,[h,t]=o.size;
      return rect([x-t/2,y-h/2,x+t/2,y+h/2],'wall');
    }).join('')+objects('Parcel box','parcel')+objects('Vehicle gate','vehicle')+
    objects('Pedestrian gate','gate')+rect(entrance,'door');
  svg+='<path class="overlay halo" d="'+other.outline.edge+'"/><path class="overlay" d="'+other.outline.edge+'"/>';
  if(detail){
    const bottom=Math.max(...treads.map(o=>o[3])),gateEnd=s.site.walkGate[1];
    const dy=bottom+1.31,wy=Math.min(...treads.map(o=>o[1]))-.65;
    svg+=stroke(last,bottom,last,dy+.11,'guide')+stroke(gate,gateEnd,gate,dy+.11,'guide');
    svg+=dim(w,east,wy,feet(yard))+dim(last,gate,dy,feet(walk));
    svg+=label(w-.83,wy-.10,'Wall','ivory')+label(Math.min(w-.83,last-.93),dy-.14,'Step','ivory')+
      label(entrance[0]-.79,(entrance[1]+entrance[3])/2,'Door','ivory')+
      stroke(gate+.12,gateY,16.20,gateY,'pointer')+label(17.07,gateY,'Gate','call')+
      label(laneMid,wy-.08,'Lane','call')+label(laneMid,dy-.12,'East','call');
  }else{
    svg+=along(a,b,1.0)+along(a,d,-1.0)+along(d,c,-1.15)+label(lane+1.0,(ny+sy)/2,'32.0 m','side',-90);
    svg+=label(laneMid,2,'3.60 m lane','side',-90)+label(laneMid,gateY+.05,'←','arrow');
    svg+=label(4.3,5.8,s.revision,'revision')+label(4.3,7.1,'House','name');
    for(const [name,title] of [['Tank service pad','Tank'],['Carport roof','Parking'],['Chicken run','Run'],['Pond','Pond']]){
      const o=byName(name)[0];
      if(o)svg+=label(...centre(bounds(o)),title,'place');
    }
    svg+='<g transform="translate(17 30)">'+label(0,0,'N','north')+
      '<path d="M0 .8L-.57 3.15L0 2.72L.57 3.15Z" class="north"/></g>';
    svg+=stroke(11,36,16,36,'scale')+stroke(11,35.76,11,36.24,'scale')+
      stroke(16,35.76,16,36.24,'scale')+label(13.5,35.2,'5 m','side');
  }
  return '<g data-plan="'+s.revision+'">'+svg+'</g>';
}

function schedule(scene,baseline){
  const number=n=>Math.round(n*10)/10;
  const names=[...new Set([...baseline.rooms,...scene.rooms].map(r=>r.name))];
  const rooms=names.map(name=>{
    const before=baseline.rooms.find(r=>r.name===name);
    const after=scene.rooms.find(r=>r.name===name);
    const {level}=(after||before);
    const group=level===2?'Roof':/courtyard|yard|porch|balcony/i.test(name)?'Outdoors':level?'First':'Ground';
    return [group,name,before?.area,after?.area];
  });
  const totals=['ground','first','main'].map((k,i)=>
    ['Gross',['Ground floor','First floor','Both floors'][i],baseline.areas[k],scene.areas[k]]);
  const options=['Ground','First','Outdoors','Roof','Gross'];
  const table=options.map(group=>{
    return '<tbody data-section="'+group+'">'+[...rooms,...totals].filter(([g])=>g===group).map(([,name,a,b])=>{
      const cells=[foot**2,1].map((k,i)=>{
        const fmt=v=>v==null?'–':(v/k).toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:1});
        const d=number(b/k-a/k);
        return '<td data-u="'+i+'">'+fmt(a)+'</td><td data-u="'+i+'">'+fmt(b)+'</td><td data-u="'+i+'" class="'+
          (d<0?'loss':d>0?'gain':'')+'">'+(!Number.isFinite(d)?'–':!d?'Same':d.toLocaleString('en-US',{signDisplay:'always',minimumFractionDigits:1}))+'</td>';
      }).join('');
      const view=scene.views.find(v=>v.name===(name==='Open terrace'?'Terrace':name));
      const title=view?'<a href="../#changes/vincy/'+walkSlug(view.name)+'">'+escape(name)+'</a>':escape(name);
      return '<tr><th scope="row">'+title+'</th>'+cells+'</tr>';
    }).join('')+'</tbody>';
  }).join('');
  const indoor=rooms.filter(([g])=>g==='Ground'||g==='First');
  const smaller=indoor.filter(([,name,a,b])=>a!=null&&number((b-a)/foot**2)<0);
  const summary=smaller.length
    ?'Indoor spaces with less area in '+scene.revision+' include '+smaller.map(([,name])=>escape(name.toLowerCase())).join(', ')+'.'
    :'All '+indoor.length+' indoor spaces keep or gain floor area in '+scene.revision+'.';
  return {table,summary,options:options.map((name,i)=>'<button aria-pressed="'+(!i)+'">'+name+'</button>').join('')};
}

export function buildFrontage(scene,baseline){
  const work=measure(scene),base=measure(baseline);
  if(JSON.stringify(scene.plot)!==JSON.stringify(baseline.plot))throw Error('Site limits differ between revisions.');
  if(!(work.yard>=15*foot && work.yard<=18*foot && work.walk>=15*foot))
    throw Error('The model no longer matches the proposed front yard and approach. Review the dimensions.');
  const plans=detail=>drawing(work,base,detail)+drawing(base,work,detail);
  const {table,summary,options}=schedule(scene,baseline);
  const squareFeet=a=>Math.round(a/foot**2).toLocaleString('en-US');
  const north=s=>squareFeet(s.rooms.find(r=>r.name==='North courtyard').area);
  const bedroom=s=>{
    const [x,y,u,v]=s.rooms.find(r=>r.name==='Bedroom 3').rect;
    return feet(u-x)+' × '+feet(v-y);
  };
  const numbers=[['yard','Main wall to plot edge'],['walk','Closed gate to step'],['threshold','Closed gate to door'],['west','West clearance']].map(([key,name])=>
    '<tr><th scope="row">'+name+'</th>'+[base,work].map(m=>'<td><strong>'+feet(m[key])+'</strong><span>'+fixed(m[key])+' m</span></td>').join('')+'</tr>').join('');
  const read=f=>readFileSync(f,'utf8');
  const woff=path=>readFileSync('node_modules/'+path+'.woff2','base64');
  const tokens={FONT:woff('@fontsource-variable/manrope/files/manrope-latin-wght-normal'),
    SERIF:woff('@fontsource/cormorant-garamond/files/cormorant-garamond-latin-600-normal'),
    CAR:fixed(work.byName('Carport roof')[0].center[1]-base.byName('Carport roof')[0].center[1]),
    TANK:fixed(scene.site.tank[1]-baseline.site.tank[1]),
    WORK:scene.revision,BASE:baseline.revision,BEFORE:feet(base.yard),AFTER:feet(work.yard),
    GAIN:fixed(work.yard-base.yard),SUMMARY:summary,
    OLDROOM:bedroom(baseline),NEWROOM:bedroom(scene),WESTGAP:fixed(work.west),
    PREVGROSS:squareFeet(baseline.areas.main),NEWGROSS:squareFeet(scene.areas.main),PREVCOURT:north(baseline),NEWCOURT:north(scene),
    MAP:plans(false),DETAIL:plans(true),NUMBERS:numbers,ROWS:table,OPTIONS:options};
  const html=read('frontage.html').replace(/@@(\w+)@@/g,(_,k)=>{
    if(tokens[k]==null)throw Error('Missing frontage field '+k);
    return tokens[k];
  });
  const notices=['@fontsource-variable/manrope','@fontsource/cormorant-garamond'].map(p=>read('node_modules/'+p+'/LICENSE')).join('\n').replaceAll('--','- -').replace(/[ \t]+$/gm,'');
  mkdirSync('../docs/frontage',{recursive:true});
  writeFileSync('../docs/frontage/index.html',html+'\n<!--\n'+notices+'\n-->\n');
}
