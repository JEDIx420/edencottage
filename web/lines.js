// Coordinates remain in A3 paper millimetres irrespective of the viewport.
const drawings = /* DRAWINGS */;
const $ = id => document.getElementById(id);
const icons = {
  services:'M4 5h5v5H4zM15 14h5v5h-5zM9 7h9v7M6 10v7h9',
  book:'M12 6C9 3 6 3 2 4v15c4-1 7-1 10 2 3-3 6-3 10-2V4c-4-1-7-1-10 2v15',
  back:'M20 12H4m7 7-7-7 7-7', arrow:'M4 12h16m-7-7 7 7-7 7', down:'m5 9 7 7 7-7',
  note:'M5 4h14q2 0 2 2v10q0 2-2 2H9l-6 4V6q0-2 2-2ZM8 9h8m-8 4h5',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4', minus:'M5 12h14', plus:'M5 12h14M12 5v14',
  fit:'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5M8 8h8v8H8z',
  ruler:'m2 16 14-14 6 6L8 22zM6 12l3 3m0-6 2 2m1-5 3 3',
  layers:'m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  focus:'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5', close:'m6 6 12 12M18 6 6 18',
  snap:'M12 3v5m0 8v5M3 12h5m8 0h5M5 5h14v14H5z',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.2 2.75q-1.2.5-1.2 2.3m0 2.8v.1',
  undo:'M10 5 4 11l6 6M4 11h10q6 0 6 6v2',
  page:'M5 3h9l5 5v13H5zM14 3v6h5M8 13h8m-8 4h5',
  cad:'M3 3h18v18H3zM4 11h7V4m4 7h6m-10 4v5',
  vector:'M3 3h5v5H3zM16 16h5v5h-5zM8 5q11 0 11 11M5 8q0 11 11 11',
  box:'m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10'
};
for (const icon of document.querySelectorAll('[data-icon]')) {
  icon.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+icons[icon.dataset.icon]+'"/></svg>';
}

const paper=$('paper'), viewport=$('viewport'), pointerMap=new Map(), aliases={};
let item, width, height, fitScale, pixels, cx, cy, zoom, drag, menu, measuring=false;
let points=[], corners=[], hover=null;
const layers=['dimensions','labels','furniture'];
const press=(id,state)=>$(id).setAttribute('aria-pressed',String(state));
const clamp=(v,a,b)=>Math.max(a,Math.min(v,b));
function point(x,y){return {x:cx+(x-width/2)/pixels,y:cy+(y-height/2)/pixels};}
function screen({x,y}){return {x:width/2+(x-cx)*pixels,y:height/2+(y-cy)*pixels};}
function local(e){
  const rect=paper.getBoundingClientRect();
  return {x:e.clientX-rect.left,y:e.clientY-rect.top};
}
function dist(a,b){return Math.hypot(a.x-b.x,a.y-b.y);}
function render(){
  const [x,y,w,h]=item.bounds;
  pixels=fitScale*zoom;
  cx=clamp(cx,x-.22*width/pixels,x+w+.22*width/pixels);
  cy=clamp(cy,y-.22*height/pixels,y+h+.22*height/pixels);
  const origin=point(0,0);
  paper.setAttribute('viewBox',[origin.x,origin.y,width/pixels,height/pixels].join(' '));
  paper.style.setProperty('--pen',(.62/pixels)+'px');
  paper.style.setProperty('--fine',(.39/pixels)+'px');
  $('zoom').textContent=Math.round(100*zoom)+'%';
  $('in').disabled=zoom>=32; $('out').disabled=zoom<=.65;
  const target=Math.min(106,width*.2)*item.scale/pixels;
  const base=10**Math.floor(Math.log10(target));
  const mm=[5,2,1].find(n=>n*base<=target)*base;
  $('bar').style.width=mm*pixels/item.scale+'px';
  $('distance').textContent=mm>=1000?mm/1000+' m':mm+' mm';
  drawMeasure();
}
function resize(){
  width=viewport.clientWidth;height=viewport.clientHeight;
  if (!width||!height) return;
  fitScale=Math.min((width-20)/item.bounds[2],(height-(height<430?30:50))/item.bounds[3]);
  hover=null;
  render();
}
function fit(){
  const [x,y,w,h]=item.bounds;
  cx=x+w/2;cy=y+h/2;zoom=1;
  resize();
}
function moveTo(anchor,at,factor){
  zoom=clamp(factor,.65,32);
  cx=anchor.x-(at.x-width/2)/(zoom*fitScale);
  cy=anchor.y-(at.y-height/2)/(zoom*fitScale);
  hover=null;
  render();
}
function scale(by,at={x:width/2,y:height/2}){
  moveTo(point(at.x,at.y),at,zoom*by);
}
function visibility(){
  const seen=new Map();
  for(const group of paper.children){
    const layer=group.getAttribute('class');
    const show=layer==='structure'||$(layer).checked;
    group.style.display=show?'':'none';
    if(!show||layer!=='structure')continue;
    for(const line of group.querySelectorAll('path:not([stroke="none"])')){
      const isWall=line.getAttribute('fill')==='#182322'&&Number(line.getAttribute('stroke-width'))>=.22;
      for(const [,x,y] of line.getAttribute('d').matchAll(/[ML]([\d.-]+) ([\d.-]+)/g)){
        const key=x+','+y;
        if(!seen.has(key)||isWall)seen.set(key,{x:+x,y:+y,isWall});
      }
    }
  }
  corners=[...seen.values()];
}
function drawMeasure(){
  const line=$('ruler');
  const a=points[0],b=points[1]||hover||a;
  // The existing review tool uses fractions of a full, uncropped A3 sheet.
  const inside=a&&a.x>=0&&a.x<=420&&a.y>=0&&a.y<=297;
  $('review').href='../#review/'+item.code+(inside?'/'+(a.x/420).toFixed(6)+'/'+(a.y/297).toFixed(6):'');
  line.toggleAttribute('hidden',!a);
  $('magnet').toggleAttribute('hidden',!hover?.snapped);
  if(hover?.snapped){
    const p=screen(hover);
    $('magnet').setAttribute('cx',p.x);$('magnet').setAttribute('cy',p.y);
  }
  $('clear').disabled=!a;
  if(!a){$('reading').textContent='Tap first point';return;}
  [a,b].map(screen).forEach(({x,y},i)=>{
    line.children[i+1].setAttribute('cx',x);line.children[i+1].setAttribute('cy',y);
    line.firstElementChild.setAttribute('x'+(i+1),x);line.firstElementChild.setAttribute('y'+(i+1),y);
  });
  const mm=dist(a,b)*item.scale, tenths=Math.round(mm/2.54);
  const unit=$('units').value;
  const distance=unit==='ft'?Math.floor(tenths/120)+'′ '+(tenths%120)/10+'″':
    unit==='m'?(mm/1000).toFixed(3)+' m':Math.round(mm).toLocaleString('en-US')+' mm';
  $('reading').textContent=b===a?'Tap end point':'≈ '+distance;
}
function toggleMeasure(state){
  measuring=state;
  press('measure',measuring);$('measureBar').hidden=!measuring;
  paper.classList.toggle('measuring',measuring);
  clearMeasure();
}
function clearMeasure(){
  points=[];hover=null;drawMeasure();
}
function pick(at,bypass=false){
  const pt=point(at.x,at.y);
  if(bypass||$('snap').getAttribute('aria-pressed')!=='true')return pt;
  let radius=10,best=pt;
  for(const corner of corners){
    // Phones round touches to pixels. Prefer solid wall corners over nearly
    // coincident finishes, but let an exact hit win at detail zoom.
    const raw=dist(pt,corner)*pixels;
    const d=corner.isWall&&raw<2?raw*.18:raw;
    if(d<radius){radius=d;best={...corner,snapped:true};}
  }
  return best;
}
function addPoint(at,bypass){
  const p=pick(at,bypass);
  if(points.length===2)points=[];
  points.push(p);hover=null;drawMeasure();
}

function gesture(tap=false){
  const [a,b]=pointerMap.values();
  if(!a){drag=null;return;}
  const at=b?{x:(a.x+b.x)/2,y:(a.y+b.y)/2}:a;
  // Keep the initial baseline during a pinch. Close or crossing fingertips
  // cannot produce a near-zero denominator or compound scale jumps.
  drag={at,anchor:point(at.x,at.y),zoom,span:b?dist(a,b):0,tap:tap&&!b};
}
paper.addEventListener('pointerdown',e=>{
  if(e.button!==0||pointerMap.size===2)return;
  paper.setPointerCapture(e.pointerId);
  pointerMap.set(e.pointerId,local(e));
  gesture(true);
});
paper.addEventListener('pointermove',e=>{
  const at=local(e);
  if(!pointerMap.has(e.pointerId)){
    if(measuring&&!pointerMap.size&&e.pointerType==='mouse'){
      hover=pick(at,e.altKey);drawMeasure();
    }
    return;
  }
  pointerMap.set(e.pointerId,at);
  const [a,b]=pointerMap.values();
  if(b){
    const span=dist(a,b);
    if(drag.crossed)return;
    if(drag.span<24){gesture();return;}
    if(span<24){drag.crossed=true;return;}
    moveTo(drag.anchor,{x:(a.x+b.x)/2,y:(a.y+b.y)/2},drag.zoom*span/drag.span);
  }else if(!drag.tap||dist(at,drag.at)>4){
    drag.tap=false;
    moveTo(drag.anchor,at,drag.zoom);
  }
});
function finish(e){
  if(!pointerMap.delete(e.pointerId))return;
  if(e.type==='pointerup'&&drag.tap&&measuring)addPoint(local(e),e.altKey);
  gesture();
}
for(const type of ['pointerup','pointercancel','lostpointercapture'])paper.addEventListener(type,finish);
paper.addEventListener('pointerleave',()=>{hover=null;drawMeasure();});
paper.addEventListener('wheel',e=>{
  e.preventDefault();
  if(!pointerMap.size)scale(Math.exp(-clamp(e.deltaY*(e.deltaMode?17:1),-180,180)*.0025),local(e));
},{passive:false});

function closeMenu(){
  if(!menu)return;
  $(menu.getAttribute('aria-controls')).hidden=true;
  menu.setAttribute('aria-expanded','false');
  menu=null;
}
for(const button of document.querySelectorAll('button[aria-controls]')){
  button.onclick=()=>{
    const current=menu;
    closeMenu();
    if(current===button)return;
    $(button.getAttribute('aria-controls')).hidden=false;
    button.setAttribute('aria-expanded','true');
    menu=button;
  };
}
document.addEventListener('pointerdown',e=>{
  if(menu&&!menu.contains(e.target)&&!$(menu.getAttribute('aria-controls')).contains(e.target))closeMenu();
});
$('in').onclick=()=>scale(1.35);$('out').onclick=()=>scale(1/1.35);
$('fit').onclick=$('zoom').onclick=fit;
$('measure').onclick=()=>toggleMeasure(!measuring);
$('end').onclick=()=>toggleMeasure(false);
$('units').onchange=drawMeasure;
$('snap').onclick=()=>{press('snap',$('snap').getAttribute('aria-pressed')!=='true');hover=null;drawMeasure();};
$('clear').onclick=clearMeasure;
$('focus').onclick=()=>{
  closeMenu();
  press('focus',document.body.classList.toggle('focus'));
  resize();
};
for(const layer of layers)$(layer).onchange=visibility;
window.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey||e.target.matches('select,input'))return;
  if(e.key==='Escape'){
    if(menu){menu.focus();closeMenu();}
    else if(measuring)toggleMeasure(false);
    else if(document.body.classList.contains('focus'))$('focus').click();
    return;
  }
  if(menu)return;
  switch(e.key.toLowerCase()){
    case 'f': $('focus').click();break;
    case 'm': $('measure').click();paper.focus();break;
    case '0':fit();break;
    case '+':case '=':scale(1.35);break;
    case '-':scale(1/1.35);break;
    case 'arrowleft':cx-=45/pixels;render();break;
    case 'arrowright':cx+=45/pixels;render();break;
    case 'arrowup':cy-=45/pixels;render();break;
    case 'arrowdown':cy+=45/pixels;render();break;
    case 'enter':if(e.target!==paper||!measuring)return;addPoint({x:width/2,y:height/2});break;
    default:return;
  }
  e.preventDefault();
});

$('vector').onclick=()=>{
  const copy=paper.cloneNode(true);
  for(const el of copy.querySelectorAll('g'))if(el.style.display==='none')el.remove();
  for(const a of ['id','class','aria-describedby','tabindex','style'])copy.removeAttribute(a);
  for(const line of copy.querySelectorAll('path[style]'))line.removeAttribute('style');
  copy.setAttribute('width','420mm');copy.setAttribute('height','297mm');
  copy.setAttribute('viewBox','0 0 420 297');
  const [x,y,w,h]=item.bounds;
  const drawing=document.createElementNS('http://www.w3.org/2000/svg','g');
  drawing.setAttribute('transform','translate('+(210-x-w/2)+' '+(147-y-h/2)+')');
  drawing.append(...copy.children);copy.append(drawing);
  const stamp=document.createElementNS('http://www.w3.org/2000/svg','text');
  stamp.setAttribute('x',12);stamp.setAttribute('y',291);stamp.setAttribute('font-size',3.5);
  stamp.textContent='Eden Cottage  /  V03  /  '+item.code+'  /  '+item.title+'  /  1:'+item.scale+' at A3'+
    ($('north').hidden?'':'  /  North up')+(item.id==='site'?'  /  ST-01 septic option':'')+'  /  Concept only  /  Verify dimensions on site';
  copy.append(stamp);
  const href=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)],{type:'image/svg+xml'}));
  const link=document.createElement('a');
  link.href=href;link.download='V03-'+item.code+'-'+item.id+'.svg';
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(href),60000);closeMenu();
};

let group;
for(const d of drawings){
  if(['site','north','section'].includes(d.id)){
    const title={site:'Plans',north:'Elevations',section:'Section & details'}[d.id];
    const heading=document.createElement('small');heading.textContent=title;$('index').append(heading);
    group=document.createElement('optgroup');group.label=title;$('list').append(group);
  }
  const link=document.createElement('a');
  link.href='#'+d.id;link.textContent=d.title;
  const code=document.createElement('em');code.textContent=d.code;link.append(code);$('index').append(link);
  group.append(new Option(d.title+' · '+d.code,d.id));
  aliases[d.code.toLowerCase()]??=d.id;
}
$('list').onchange=()=>{location.hash=$('list').value;};
function openDrawing(){
  const key=location.hash.slice(1).toLowerCase();
  item=drawings.find(d=>d.id===(aliases[key]||key))||drawings[1];
  closeMenu();pointerMap.clear();drag=null;
  const {id,title,code}=item;
  document.title=title+' · '+code+' · Eden Cottage V03';
  $('list').value=id;
  for(const link of $('index').querySelectorAll('a')){
    if(link.hash==='#'+id)link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  }
  $('title').textContent=$('selected').textContent=title;
  $('code').textContent=code;
  $('sheet').textContent=code+' · 1:'+item.scale+' at A3';
  $('reserve').hidden=id!=='site';
  $('north').hidden=!['site','ground','first','roof','entry'].includes(id);
  $('downloadTitle').textContent=code+' · '+title;
  $('pdf').href='../current/'+code+'.pdf?v=V03-services';
  $('cad').href='../current/'+(code.startsWith('A-1')?'Plans':'Site-and-elevations')+'.dxf?v=V03-services';
  const source=$('drawing-'+id).content.firstElementChild.cloneNode(true);
  for(const a of source.attributes)paper.setAttribute(a.name,a.value);
  paper.replaceChildren(...source.children);
  for(const line of paper.querySelectorAll('path[stroke-width]')){
    const stroke=Number(line.getAttribute('stroke-width'));
    line.style.strokeWidth='max('+stroke+'px, var('+(stroke<.12?'--fine':'--pen')+'))';
  }
  paper.setAttribute('aria-label',title+' · '+code+' · V03 concept drawing');
  for(const layer of layers)$(layer).parentElement.hidden=!item.layers.includes(layer);
  visibility();clearMeasure();fit();
}
window.addEventListener('hashchange',openDrawing);
openDrawing();
new ResizeObserver(resize).observe(viewport);
