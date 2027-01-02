import {systems,keys,palette,identify,serviceMode,networkFit} from './utilities.js';
import {assembly} from './assembly.js';
import {comparison} from './comparison.js';
import {library} from './library.js';
import * as T from 'three';
import {assemble} from './architecture.js';
import {navigation,clamp,levelNames,walkSlug} from './navigation.js';

const model=__EDEN_SCENE__;
const $=id=>document.getElementById(id);
const all=s=>[...document.querySelectorAll(s)];
const icons={
  drawing:'M3 3h18v18H3zM3 13h6m3 0h9M13 3v5m0 3v2M9 13v8',
  compare:'M3 5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM12 3v18M8 9l-2 3 2 3M16 9l2 3-2 3',
  arrows:'M8 7l-5 5 5 5m8-10 5 5-5 5M12 4v16',
  xray:'M12 2 2 7v10l10 5 10-5V7zM2 7l10 5 10-5M12 12v10m0-20v10M2 17l10-5 10 5',
  message:'M6 18H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-8l-6 4ZM7 9h10M7 13h6',
  download:'M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4',
  pen:'M14 5l5 5M4 20l5-1L21 7a2 2 0 0 0 0-3l-1-1a2 2 0 0 0-3 0L5 15z',
  open:'M13 4h7v7M20 4l-9 9M9 5H5a1 1 0 0 0-1 1v13a1 1 0 0 0 1 1h13a1 1 0 0 0 1-1v-4',
  pin:'M19 10c0 5-7 12-7 12S5 15 5 10a7 7 0 1 1 14 0ZM14.5 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Z',
  tag:'M3 4h8l10 10-7 7L3 11zM7 8h.1',play:'M6 4L20 12 6 20Z',stop:'M5 5H19V19H5Z',screen:'M4 9V4H9M15 4H20V9M20 15V20H15M9 20H4V15',
  help:'M21 12A9 9 0 1 1 3 12 9 9 0 1 1 21 12ZM9.5 9a2.5 2.5 0 1 1 4.3 1.8c-1 1-1.8 1-1.8 2.7M12 16.5v.05',
  orbit:'M18 12a6 6 0 1 1-12 0 6 6 0 1 1 12 0ZM19 7c5 0 4.5 4-5.5 8.1S-1 16 5 11',
  walk:'M15.5 4a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0ZM5.5 12l2-4 5-1 3.5 4 3 .5M12.5 7l-2 7 4 2.5 2 5M10 14l-2 5-3.5 2',
  stack:'M2 8l10-5 10 5-10 5ZM2 12l10 5 10-5M2 16l10 5 10-5',
  roof:'M3 20h18M4 17V7h16v10M2 7h20M9 7V4h6v3M8 12h8',
  first:'M4 20V4h16v16zM4 12h16M7 8h10M7 9h10M7 7h10',
  ground:'M4 20V4h16v16zM4 12h16M7 16h10M7 17h10M7 15h10',
  grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  reset:'M4 5v6h6M4 11a8.2 8.2 0 1 1 2.5 7',
  up:'M5 15l7-7 7 7',plus:'M5 12h14M12 5v14',minus:'M5 12h14',close:'M6 6l12 12M6 18L18 6'
};
const svg=key=>'<svg viewBox="0 0 24 24" fill="'+(['play','stop'].includes(key)?'currentColor':'none')+'" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.65"><path d="'+icons[key]+'"/></svg>';
all('[data-icon]').forEach(el=>el.innerHTML=svg(el.dataset.icon));

let suspend=()=>0;
const files=$('library');
function start(){
  const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance',alpha:false});
  const cam=new T.PerspectiveCamera(38,1,.035,245),issued=navigation(model);
  let nav=issued;
  const canvas=renderer.domElement;
  $('stage').append(canvas);
  // A working proposal is optional. Only the accepted design owns the regular tour.
  const current=makeView(model),proposal=__VINCY__;
  let design,proposalNav;
  function workingNavigation(){
    return proposalNav??=navigation(proposal.model);
  }
  const floors=all('[data-level]'),reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
  const floorViews=['ground','first','roof'];
  const cx=model.width/2,cy=model.depth/2;
  let xray=false;
  const hiddenLayers=new Set(['offset',...keys]);
  let catalog=false,selected='power',picked='';
  for(const {id,title} of systems){
    const b=document.createElement('button');
    b.textContent=title;b.dataset.layer=id;b.style.setProperty('--dot',palette[id]);
    $('networks').append(b);
  }
  const other=$('switches').querySelector('[data-layer=septic]').cloneNode(true);
  other.textContent='Septic';$('networks').append(other);
  const layerState=()=>{
    const pending=nav!==issued;
    $('serviceMode').disabled=$('septicFocus').disabled=pending;
    for(const b of all('[data-layer="septic"]'))b.disabled=pending;
    const showing=keys.filter(k=>!hiddenLayers.has(k));
    for(const el of all('[data-layer]'))el.setAttribute('aria-pressed',!hiddenLayers.has(el.dataset.layer));
    $('buildingMode').setAttribute('aria-pressed',!catalog);
    $('serviceMode').setAttribute('aria-pressed',catalog);
    $('switches').hidden=catalog;
    $('networks').hidden=$('allSystems').hidden=$('onlySystem').hidden=!catalog;
    $('allSystems').textContent=showing.length===keys.length?'Clear all':'Show all';
    $('onlySystem').disabled=!showing.length;
    $('offsetNote').hidden=catalog||hiddenLayers.has('offset');
    const septic=featured==='septic'&&!hiddenLayers.has('septic');
    const current=systems.find(s=>s.id===selected);
    $('routeNote').textContent=picked||(septic?'ST-01 · North lawn, 1.51 m to boundary. Sewer, wells, levels and disposal unverified.':
      catalog?(showing.length>1?showing.length+' systems visible · Tap a line or point to identify it.':
        showing.length?current.note:'Select a service to trace it.'):showing.length?showing.length+' service layers on · Open Services to change.':'');
    $('routeNote').hidden=!$('routeNote').textContent;
    $('hold').textContent=pending?'Switch to Current for '+model.revision+' services. The proposal needs new routes and a septic site.':catalog?'Proposed '+model.revision+' routes · No installation details.':'Study only · Frame and foundations pending.';
    const link=$('layers').querySelector('[data-study]');
    link.dataset.study=catalog?'Coordination-'+model.revision+'.pdf':'index.html#materials';
    link.textContent=catalog?'Services & site PDF ↗':'Materials & quantities ↗';
    link.href=new URL(catalog?'Coordination-'+model.revision+'.pdf':'index.html#materials',location.protocol==='file:'?'https://jedix420.github.io/edencottage/current/':new URL('current/',location.href)).href;
    dirty=true;
  };
  let drawn=false,gateOpen=false,gatePosition=0;
  const gate=$('gatePreview');
  const activeModel=()=>nav===issued?model:proposal.model;
  const gateView=()=>walking&&player?.preset?.name==='Vehicle gate'&&!xray;
  gate.onclick=()=>{
    gateOpen=!gateOpen;
    gate.textContent=gateOpen?'Close gate':'Open gate';
    dirty=true;
  };
  const curtains=$('curtains');
  curtains.onclick=()=>{
    drawn=!drawn;
    curtains.textContent=drawn?'Open curtains':'Close curtains';
    dirty=true;
  };
  $('previewOptions').append(gate,curtains);
  let walking=false,level=-1,dirty=true,tour=-1,since=0;
  let player,orbit,goal,northUp=false,featured=null,feedback;
  function destination(){
    if(!$('places').hidden)return 'rooms';
    if(walking&&player.preset)return walkSlug(player.preset.name);
    if(xray)return featured==='septic'?'septic':catalog?'services':hiddenLayers.has('offset')?'xray':'offsets';
    if(level>=0)return floorViews[level];
    return northUp?'site':featured||'';
  }
  const compass=$('north');
  const heldKeys=new Set(),pointers=new Map(),joy={x:0,y:0};
  const point=new T.Vector3();
  let hotspots;
  function buildTags(){
    $('tags').replaceChildren();
    hotspots=nav.places.filter(v=>v.room).sort((a,b)=>b.room.area-a.room.area).map(v=>{
      const el=document.createElement('button');
      el.textContent=v.name;
      el.title='Enter '+v.name;
      el.onclick=()=>visit(v);
      $('tags').append(el);
      const [x,y]=v.room.label;
      return {el,level:v.level,anchor:new T.Vector3(x,model.heights[v.level]+1.1,y),width:0};
    });
  }
  let labels=true;
  $('labels').onclick=()=>{
    labels=!labels;
    $('labels').setAttribute('aria-pressed',labels);
    dirty=true;
  };
  function labelRooms(){
    const hidden=xray||walking||level===-1||document.body.classList.contains('splitting');
    $('labels').hidden=hidden;
    $('tags').hidden=!labels||hidden||orbit.pitch<.81;
    if($('tags').hidden)return;
    const compassBox=compass.getBoundingClientRect();
    const occupied=[[(compassBox.left+compassBox.right)/2,(compassBox.top+compassBox.bottom)/2,compassBox.width/2+4]];
    for(const tag of hotspots){
      const {el,anchor}=tag;
      if(tag.level!==level){el.hidden=true;continue;}
      point.copy(anchor).project(cam);
      const x=(1+point.x)*innerWidth/2,y=(1-point.y)*innerHeight/2;
      const w=(innerWidth<760?5.2:6.3)*el.textContent.length/2+14;
      const visible=x>w+6&&x<innerWidth-w-6&&y>(compare.active&&innerWidth<760?124:84)&&y<innerHeight-119&&point.z<1&&
        !occupied.some(([a,b,c])=>Math.abs(b-y)<31&&Math.abs(a-x)<w+c+5);
      el.hidden=!visible;
      if(visible){
        occupied.push([x,y,w]);
        el.style.transform='translate('+Math.round(x)+'px,'+Math.round(y)+'px) translate(-50%,-50%)';
      }
    }
  }
  const showStates=()=>{
    document.body.classList.toggle('walking',walking);
    $('orbit').setAttribute('aria-pressed',!walking);
    $('walk').setAttribute('aria-pressed',walking);
    $('tour').setAttribute('aria-pressed',tour!==-1);
    $('tour').querySelector('span').textContent=tour===-1?'Guided tour':'Stop';
    $('tour').setAttribute('aria-label',tour===-1?'Guided tour':'Stop tour');
    $('tour').querySelector('i').innerHTML=svg(tour===-1?'play':'stop');
    $('hint').textContent=tour!==-1?'Guided tour   ·   '+(tour+1)+' / '+model.views.length+'   ·   '+model.views[tour].name:
      walking?'W A S D to move   ·   Drag to look   ·   Doors open':
        (level===-1?'Drag to orbit   ·   Scroll to zoom   ·   Right-drag to pan':'Cutaway   ·   Select a room to enter');
    floors.forEach(el=>el.setAttribute('aria-pressed',+el.dataset.level===level));
    document.body.classList.toggle('inspecting',xray);
    $('layers').hidden=!xray;
    $('zoom').hidden=xray;
    $('xray').setAttribute('aria-pressed',xray);
    if(xray){
      layerState();
      $('hint').textContent=serviceMode(hiddenLayers)?'Tap a route to identify   ·   Select a floor to isolate it':'Tap a layer to toggle   ·   Drag to orbit';
    }
    if(compare.active)compare.sync();
    dirty=true;
  };
  function closeMenu(){
    const roomsOpen=!$('places').hidden;
    $('places').hidden=true;
    $('rooms').setAttribute('aria-expanded',false);
    $('hint').style.visibility='';
    $('guide').close();
    if(roomsOpen&&compare.active)compare.sync();
  }
  function stop(){
    if(tour!==-1){tour=-1;showStates();}
  }
  function dropKeys(){
    heldKeys.clear();joy.x=joy.y=0;
    $('stick').firstElementChild.style.transform='';
  }
  function curtain(){
    if(reduced)return;
    $('stage').animate([{opacity:.38,filter:'blur(5px)'},{opacity:1,filter:'none'}],{duration:420,easing:'ease-out'});
  }
  function fit(l){
    const portrait=innerHeight>innerWidth;
    if(xray&&featured==='septic'){
      const fov=portrait?52:38;
      return {x:4.8,y:-2.2,z:-.87,azimuth:Math.PI,pitch:1.02,
        distance:Math.max(6.3,4.1/cam.aspect)/Math.tan(fov*Math.PI/360),fov};
    }
    if(featured==='solar'&&l===-1&&!xray){
      const fov=portrait?56:38;
      return {x:5.92,y:6.6,z:7.09,azimuth:2.68,pitch:1.085,
        distance:Math.max(9.1,10.2/cam.aspect)/Math.tan(fov*Math.PI/360),fov};
    }
    if(featured==='exterior'&&l===-1&&!xray){
      const fov=portrait?60:36,half=Math.max(6.1,(portrait?9.6:10.6)/cam.aspect);
      return {x:11.5,y:6.1,z:3.64,azimuth:1.79,pitch:-.041,distance:half/Math.tan(fov*Math.PI/360),fov};
    }
    if(northUp){
      // Plan +Y is south (world +Z). Looking from the south puts east on the
      // right. Stay just short of the vertical to keep lookAt well defined.
      const whole=l===-1,fov=portrait?44:30;
      const margin=7.95;
      const size=Math.max(whole?(portrait?31:28.5):11.65,(whole?12.4:margin)/cam.aspect);
      return {x:cx+(whole?1.9:0),y:whole?15.4:cy,z:whole?5:model.heights[l]+1.12,
        azimuth:0,pitch:Math.PI/2-.0001,distance:size/Math.tan(fov*Math.PI/360),fov};
    }
    if(xray&&l===-1){
      const fov=portrait?52:37;
      return {x:cx,y:cy+1.1,z:3.75,azimuth:2.33,pitch:.48,distance:Math.max(35,12.8/(Math.tan(fov*Math.PI/360)*cam.aspect)),fov};
    }
    const aim=l===-1?3.2:model.heights[l]+1.04;
    const pitch=l===-1?.244:1.218;
    const fov=portrait?53:36;
    const halfWidth=l===-1?(portrait?11.2:9.65):8.15;
    const distance=Math.max(l===-1?28.5:27.2,halfWidth/(Math.tan(fov*Math.PI/360)*cam.aspect));
    return {x:cx,y:cy+(l===-1&&portrait?.6:-.4),z:aim,azimuth:l===-1?Math.PI-.985:Math.PI-.185,pitch,distance,fov};
  }
  function orbitAt(l,snap=false,align=false,feature=null){
    $('recover').hidden=true;
    featured=feature;
    northUp=align;
    if(!align)compass.classList.remove('feedback');
    closeMenu();stop();dropKeys();
    const jump=walking;
    picked='';
    walking=false;level=l;goal=fit(l);
    if(snap||jump||reduced){orbit={...goal};if(jump)curtain();}
    else goal.azimuth=orbit.azimuth+Math.atan2(Math.sin(goal.azimuth-orbit.azimuth),Math.cos(goal.azimuth-orbit.azimuth));
    showStates();
  }
  function pose(view,route=nav){
    const [x,y,z]=view.eye,[a,b,c]=view.target,level=view.level;
    return {x,y,preset:view,floor:level===0?route.grade(x,y):model.heights[level],height:z,level,flight:null,
      yaw:Math.atan2(a-x,b-y),pitch:Math.atan2(c-z,Math.hypot(b-y,a-x))};
  }
  function visit(view,animate=true){
    player=pose(view);
    closeMenu();dropKeys();
    $('recover').hidden=true;
    xray=false;walking=true;level=view.level;

    if(animate)curtain();
    showStates();
  }
  function enter(l){
    stop();visit(nav.places.find(v=>v.level===l&&(l!==0||v.name==='East gate')));
  }
  function tourVisit(i){
    tour=i;since=performance.now();
    visit(nav.places[tour]);
    if(!reduced)player.yaw-=.22;
  }
  // Keep the model in metres and convert the full area before rounding for display.
  const roomArea=m2=>(m2 / 0.3048**2).toFixed(1)+' sq ft';
  function buildRooms(){
    $('placeList').replaceChildren();
    $('places').querySelector('h2').textContent=nav===issued?'Visit a room':'Vincy Design';
    for(let l=0;l<=2;l++){
      const title=document.createElement('h3');
      title.textContent=levelNames[l];
      if(activeModel().areas&&l<2){
        const area=activeModel().areas[floorViews[l]];
        title.textContent+='  ·  '+Math.round(area/.3048**2).toLocaleString('en-US')+' sq ft';
      }
      $('placeList').append(title);
      for(const v of nav.places.filter(p=>p.level===l)){
        const b=document.createElement('button');
        b.textContent=v.name;
        if(v.room){const a=document.createElement('span');a.textContent=roomArea(v.room.area);b.append(a);}
        b.onclick=()=>{stop();visit(v);};
        $('placeList').append(b);
      }
    }
  }
  buildTags();buildRooms();

  // Match moved rooms by use. For a new space, compare to the nearest equivalent.
  function counterpart(view,route){
    const exact=route.places.find(p=>p.name===view.name&&p.level===view.level);
    if(exact)return exact;
    const aliases=proposal?.model.correspondence||model.correspondence||{};
    const other=route===issued?aliases[view.name]:Object.keys(aliases).find(k=>aliases[k]===view.name);
    const name=route===issued?other||view.name:
      (view.name==='Bath 3'?other:view.name);
    const lookup=n=>route.places.find(p=>p.name===n&&p.level===view.level);
    return lookup(name)||lookup(other)||lookup(view.name);
  }
  function select(mode){
    document.body.classList.toggle('splitting',mode==='split');
    $('brand').querySelector('p').textContent='Thirumala  ·  '+({vincy:'Vincy Design',current:'Concept '+model.revision,split:'Design comparison'})[mode];
    const next=mode==='current'||!proposal?issued:workingNavigation();
    if(next!==nav){
      const scroll=$('placeList').scrollTop;
      nav=next;
      if(nav!==issued){
        catalog=false;picked='';hideServices();
        if(featured==='septic')featured='';
      }
      if(walking){
        const peer=player.preset&&counterpart(player.preset,nav);
        if(peer)player=pose(peer);
        else if(player.flight!==null||!nav.clear(player.x,player.y,level))
          player=pose(nav.places.find(v=>v.level===level));
        else{
          player.preset=null;
          player.floor=level===0?nav.grade(player.x,player.y):model.heights[level];
        }
      }
      buildTags();buildRooms();
      $('placeList').scrollTop=scroll;
    }
    if(xray)layerState();
    dirty=true;
  }
  $('tour').onclick=()=>tour===-1?tourVisit(0):stop();
  $('orbit').onclick=()=>orbitAt(level);
  $('walk').onclick=()=>{if(!walking)enter(Math.max(0,level));else stop();};
  $('reset').onclick=()=>{
    hiddenLayers.clear();hideServices();hiddenLayers.add('offset');catalog=false;picked='';layerState();
    xray=false;orbitAt(-1);
  };
  const hideServices=()=>keys.forEach(key=>hiddenLayers.add(key));
  function enable(id){
    hideServices();
    selected=id;hiddenLayers.delete(id);hiddenLayers.add('offset');picked='';
  }
  function panel(services){
    catalog=services;picked='';
    if(catalog&&!serviceMode(hiddenLayers))enable(selected);
    layerState();showStates();
  }
  $('buildingMode').onclick=()=>panel(false);
  $('serviceMode').onclick=()=>panel(true);
  $('allSystems').onclick=()=>{
    if(keys.every(k=>!hiddenLayers.has(k)))hideServices();
    else keys.forEach(k=>hiddenLayers.delete(k));
    picked='';showStates();
  };
  $('onlySystem').onclick=()=>{enable(selected);showStates();};
  $('layerFit').onclick=()=>{
    picked='';orbitAt(level,true,level>=0);
    if(serviceMode(hiddenLayers)){
      const phone=innerWidth<=760&&innerHeight>540;
      const rect=$('layers').getBoundingClientRect();
      const w=phone?.92:Math.max(.4,1-(rect.right+126)/innerWidth);
      const h=phone?Math.max(.22,($('floors').getBoundingClientRect().top-rect.bottom-14)/innerHeight):Math.max(.4,1-235/innerHeight);
      goal=networkFit(level,hiddenLayers,cam.aspect,w,h);orbit={...goal};dirty=true;
    }
  };
  $('recover').onclick=()=>orbitAt(level,true,northUp,featured);
  function septicView(){
    xray=true;catalog=true;enable('waste');hiddenLayers.delete('septic');
    orbitAt(0,true,false,'septic');
  }
  $('septicFocus').onclick=septicView;
  layerState();
  for(const button of all('[data-layer]')){
    const key=button.dataset.layer;
    button.onclick=()=>{
      if(hiddenLayers.has(key))hiddenLayers.delete(key);else hiddenLayers.add(key);
      picked='';
      if(keys.includes(key))selected=hiddenLayers.has(key)?keys.find(k=>!hiddenLayers.has(k))||key:key;
      showStates();
      if(key==='offset'&&!hiddenLayers.has(key)&&level===0)orbitAt(1);
    };
  }
  $('layersToggle').onclick=()=>{
    const folded=$('layers').classList.toggle('folded');
    $('layersToggle').setAttribute('aria-expanded',!folded);dirty=true;
  };
  $('xray').onclick=()=>{xray=!xray;orbitAt(level);};
  compass.onclick=()=>{
    orbitAt(level,false,true);
    compass.classList.add('feedback');
    clearTimeout(feedback);
    feedback=setTimeout(()=>compass.classList.remove('feedback'),1450);
  };
  function openRooms(){
    stop();
    $('places').hidden=false;
    $('hint').style.visibility='hidden';
    $('rooms').setAttribute('aria-expanded',true);
    const heading=$('places').querySelectorAll('h3')[Math.max(level,0)];
    $('placeList').scrollTop=heading.offsetTop-$('placeList').offsetTop-8;
    if(compare.active)compare.sync();
  }
  $('rooms').onclick=()=>$('places').hidden?openRooms():closeMenu();
  $('help').onclick=()=>{stop();closeMenu();dropKeys();$('guide').showModal();};
  all('[data-close]').forEach(b=>b.onclick=closeMenu);
  $('guide').onclick=e=>{if(e.target===$('guide')&&(e.offsetX<0||e.offsetX>e.target.clientWidth||e.offsetY<0||e.offsetY>e.target.clientHeight))closeMenu();};
  if(!document.fullscreenEnabled)$('screen').hidden=true;
  $('screen').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  floors.forEach(el=>el.onclick=()=>{
    const l=+el.dataset.level;
    if(walking&&l!==-1)enter(l);
    else orbitAt(l,false,!walking&&(northUp||activeModel().site.courts&&l>=0));
  });
  function zoom(scale){
    $('recover').hidden=xray;
    const base=fit(level).distance;
    goal.distance=clamp(scale*goal.distance,Math.min(5.2,base*.35),Math.min(base*1.7,121));
    dirty=true;
  }
  $('closer').onclick=()=>zoom(.81);
  $('farther').onclick=()=>zoom(1.23);
  function pan(dx,dy){
    $('recover').hidden=xray;
    const a=goal.azimuth,m=goal.distance*Math.tan(goal.fov*Math.PI/360)*2/innerHeight;
    goal.x=clamp(goal.x-m*(Math.cos(a)*dx+Math.sin(a)*dy),-5,20);
    goal.y=clamp(goal.y+m*(Math.sin(a)*dx-Math.cos(a)*dy),-10,34);
  }
  const drag=(dx,dy,shift)=>{
    if(walking){
      player.yaw+=dx*.0045;
      player.pitch=clamp(player.pitch+dy*.0045,-1.41,1.41);
    }else if(shift)pan(dx,dy);
    else{
      northUp=false;featured=null;
      compass.classList.remove('feedback');
      goal.azimuth-=dx*.006;
      goal.pitch=clamp(goal.pitch+dy*.005,Math.min(.028,goal.pitch),1.556);
    }
    dirty=true;
  };
  canvas.oncontextmenu=e=>e.preventDefault();
  canvas.addEventListener('wheel',e=>{
    e.preventDefault();
    if(!walking)zoom(Math.exp(clamp(e.deltaY,-150,150)*.00144));
  },{passive:false});
  canvas.onpointerdown=e=>{
    stop();closeMenu();canvas.setPointerCapture(e.pointerId);
    if(pointers.size>=2)return;
    if(pointers.size)for(const p of pointers.values())p.moved=true;
    pointers.set(e.pointerId,{moved:pointers.size>0,x0:e.clientX,y0:e.clientY,x:e.clientX,y:e.clientY,pan:e.button===2||e.button===1||e.shiftKey});
  };
  canvas.onpointermove=e=>{
    const a=pointers.get(e.pointerId);
    if(!a)return;
    const dx=e.clientX-a.x,dy=e.clientY-a.y;
    if(Math.hypot(a.x0-e.clientX,a.y0-e.clientY)>5)a.moved=true;
    if(pointers.size===1){if(e.pointerType==='touch'&&!a.moved)return;drag(dx,dy,a.pan||e.shiftKey);}
    else if(!walking){
      const b=[...pointers.values()].find(p=>p!==a);
      const old=Math.hypot(a.x-b.x,a.y-b.y),now=Math.hypot(e.clientX-b.x,e.clientY-b.y);
      if(Math.min(now,old)<26||Math.max(now/old,old/now)>1.7){a.x=e.clientX;a.y=e.clientY;return;}
      zoom(old/now);
      pan(dx*.5,dy*.5);
    }
    a.x=e.clientX;a.y=e.clientY;
  };
  canvas.onpointerup=e=>{
    const p=pointers.get(e.pointerId);
    pointers.delete(e.pointerId);
    if(p&&!p.moved&&xray&&serviceMode(hiddenLayers)){
      const hit=identify(cam,e.clientX,e.clientY,level,hiddenLayers);
      picked='';
      if(hit){
        if(hit.key!=='septic')selected=hit.key;
        picked=(systems.find(s=>s.id===hit.key)?.title||'Septic')+' · '+hit.label;
      }
      layerState();
    }
  };
  canvas.onpointercancel=canvas.onlostpointercapture=e=>pointers.delete(e.pointerId);
  canvas.ondblclick=e=>e.preventDefault();
  const stick=$('stick');
  let stickId=null;
  function stickMove(e){
    if(e.pointerId!==stickId)return;
    const rect=stick.getBoundingClientRect(),dx=e.clientX-rect.x-rect.width/2,dy=e.clientY-rect.y-rect.height/2;
    const range=rect.width*.31,n=Math.max(range,Math.hypot(dx,dy));
    joy.x=dx/n;joy.y=dy/n;
    stick.firstElementChild.style.transform='translate('+joy.x*range+'px,'+joy.y*range+'px)';
  }
  stick.onpointerdown=e=>{stop();closeMenu();stick.setPointerCapture(e.pointerId);stickId=e.pointerId;stickMove(e);};
  stick.onpointermove=stickMove;
  stick.onpointerup=stick.onpointercancel=stick.onlostpointercapture=e=>{
    if(e.pointerId===stickId){stickId=null;dropKeys();}
  };
  suspend=()=>{
    stop();closeMenu();dropKeys();pointers.clear();stickId=null;
    return level;
  };
  const compare=comparison({changes:__CHANGES__,approved:__ACCEPTED__,revision:model.revision,distinct:!!proposal,suspend,goTo,destination,select,
    redraw:()=>{if(proposal)dirty=true;}});
  const movement=['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'];
  addEventListener('keydown',e=>{
    if(files.open)return;
    if(e.key==='Escape'){
      if(compare.active&&$('places').hidden)compare.escape();
      else{closeMenu();stop();}
      return;
    }
    if(e.target===$('split')&&e.key.startsWith('Arrow'))return;
    if($('guide').open||e.metaKey||e.altKey||e.ctrlKey||!movement.includes(e.code))return;
    e.preventDefault();stop();closeMenu();heldKeys.add(e.code);
  });
  addEventListener('keyup',e=>heldKeys.delete(e.code));
  addEventListener('blur',()=>{dropKeys();pointers.clear();});
  const held=(...codes)=>Number(codes.some(code=>heldKeys.has(code)));
  function move(dt){
    const side=joy.x+held('KeyD','ArrowRight')-held('KeyA','ArrowLeft');
    const forward=-joy.y+held('KeyW','ArrowUp')-held('KeyS','ArrowDown');
    if(!side&&!forward)return;
    if(!walking){drag(side*dt*-210,forward*dt*170,false);return;}
    const speed=1.86*dt/Math.max(1,Math.hypot(side,forward)),a=player.yaw;
    const dx=(forward*Math.sin(a)-side*Math.cos(a))*speed,dy=(forward*Math.cos(a)+side*Math.sin(a))*speed;
    nav.move(player,dx,dy);
    if(player.preset&&Math.hypot(player.x-player.preset.eye[0],player.y-player.preset.eye[1])>.37)player.preset=null;
    if(level!==player.level){level=player.level;showStates();}
    dirty=true;
  }
  function resize(){
    renderer.setPixelRatio(Math.min(devicePixelRatio,innerWidth>750?1.6:2));
    renderer.setSize(innerWidth,innerHeight);
    cam.aspect=innerWidth/innerHeight;
    if(!walking&&goal){
      const next=fit(level);
      goal.fov=next.fov;goal.distance=next.distance;
    }
    dirty=true;
  }
  function makeView(data,offsets){
    const scene=new T.Scene(),display=assemble(renderer,scene,data),haze=scene.fog.density;
    let inspect;
    return {
      flock:display.flock,
      draw(){
        if(xray){
          inspect??=assembly(data,offsets);
          renderer.render(inspect(level,hiddenLayers),cam);
        }else{
          // Update shadows immediately before each revision is drawn.
          display(level,walking,drawn,player,gatePosition);
          scene.fog.density=walking?haze:haze*(1-.82*T.MathUtils.smoothstep(orbit.pitch,1.24,1.56));
          renderer.render(scene,cam);
        }
      }
    };
  }
  function walkCamera({x,y,height,yaw,pitch}){
    cam.position.set(x,height,y);
    point.set(Math.cos(pitch)*Math.sin(yaw),Math.sin(pitch),Math.cos(pitch)*Math.cos(yaw)).add(cam.position);
    cam.lookAt(point);
  }
  function render(){
    gate.hidden=!gateView();
    if(gate.hidden&&gateOpen){
      gateOpen=false;gatePosition=0;
      gate.textContent='Open gate';
    }
    curtains.hidden=xray||!gate.hidden||!activeModel().curtains?.length;
    if(walking){
      cam.fov=cam.aspect<.95?86:70;
      walkCamera(player);
      $('where').textContent=player.preset?.name||nav.describe(player);
      $('location').textContent=levelNames[level];
      nav.map(player,$('plan'));
    }else{
      const {x,y,z,azimuth,pitch,distance,fov}=orbit;
      cam.fov=fov;
      // Orthogonal compass projection of geographic north onto the plan.
      compass.style.setProperty('--bearing',azimuth+'rad');
      cam.position.set(x+distance*Math.cos(pitch)*Math.sin(azimuth),z+distance*Math.sin(pitch),y+distance*Math.cos(pitch)*Math.cos(azimuth));
      cam.lookAt(x,z,y);
    }
    if(xray&&!$('layers').classList.contains('folded')){
      // Keep the focus in the portion of the canvas below or beside the panel.
      const rect=$('layers').getBoundingClientRect(),phone=innerWidth<=760&&innerHeight>540;
      const bottom=$('floors').getBoundingClientRect().top;
      const shiftX=phone?0:Math.max(0,(rect.right-100)/2);
      const shiftY=phone?Math.max(0,Math.min(innerHeight*.18,(rect.bottom+bottom-innerHeight)/2)):0;
      cam.setViewOffset(innerWidth,innerHeight,-shiftX,-shiftY,innerWidth,innerHeight);
    }else if(cam.view?.enabled)cam.clearViewOffset();
    cam.updateProjectionMatrix();
    const fraction=proposal?compare.fraction:1;
    if(nav===issued)current.draw();
    else{
      if(!design){
        // Prepare opening panels and allocate the alternate scene only on demand.
        workingNavigation();
        design=makeView(proposal.model,proposal.offsets);
      }
      design.draw();
      if(fraction>0){
        renderer.setScissor(0,0,innerWidth*fraction,innerHeight);
        renderer.setScissorTest(true);
        const peer=walking&&player.preset&&counterpart(player.preset,issued);
        if(peer){
          const base=pose(player.preset),other=pose(peer,issued);
          other.yaw+=player.yaw-base.yaw;
          other.pitch+=player.pitch-base.pitch;
          other.height+=player.height-base.height;
          walkCamera(other);
        }
        try{current.draw();}finally{
          renderer.setScissorTest(false);
          if(peer)walkCamera(player);
        }
      }
    }
    labelRooms();
    dirty=false;
  }
  let last=performance.now();
  function tick(now){
    const dt=clamp((now-last)/1000,0,.08);last=now;
    if(!document.hidden&&!files.open){
      if(tour!==-1){
        const elapsed=(now-since)/1000;
        if(elapsed>5.5){
          if(tour+1===model.views.length)stop();
          else tourVisit(tour+1);
        }else if(!reduced){player.yaw+=.08*dt;dirty=true;}
      }
      move(dt);
      if(gatePosition!==Number(gateOpen)){
        const dir=gateOpen?1:-1;
        gatePosition=reduced?Number(gateOpen):clamp(gatePosition+dir*dt*.62,0,1);
        dirty=true;
      }
      const blend=reduced?1:1-Math.exp(-13*dt);
      if(!walking){
        for(const k of Object.keys(goal)){
          const diff=goal[k]-orbit[k];
          if(diff){orbit[k]+=Math.abs(diff)<.00005?diff:diff*blend;dirty=true;}
        }
      }else{
        const diff=player.floor+1.58-player.height;
        if(Math.abs(diff)>.0001){player.height+=blend*diff;dirty=true;}
      }
      if(!xray&&!reduced&&((walking&&player.y>16)||(!walking&&(northUp||orbit.y>14||cam.position.z>20)))){
        if(current.flock(now))dirty=true;
        if(design&&compare.active&&design.flock(now))dirty=true;
      }
      if(dirty)render();
    }
    requestAnimationFrame(tick);
  }
  addEventListener('resize',resize);
  function goTo(slug){
    if(nav!==issued&&['services','septic',...keys].includes(slug))slug='xray';
    if(slug==='rooms')return openRooms();
    const floor=floorViews.indexOf(slug);
    if(floor>=0){xray=false;orbitAt(floor,true,true);}
    if(slug==='exterior'||slug==='solar'){
      xray=false;
      orbitAt(-1,true,false,activeModel().site.courts?slug:null);
    }
    if(slug==='site'){xray=false;orbitAt(-1,true,true);}
    if(slug==='septic')return septicView();
    if(slug==='services'||keys.includes(slug)){
      xray=true;catalog=true;enable(slug==='services'?'power':slug);orbitAt(-1,true);
    }
    if(slug==='xray'||slug==='offsets'){
      catalog=false;picked='';hideServices();hiddenLayers.add('offset');layerState();
    }
    if(slug==='offsets'){xray=true;hiddenLayers.delete('offset');layerState();orbitAt(1,true,true);}
    if(slug==='xray'){xray=true;orbitAt(-1,true);}
    if(!slug.startsWith('walk/'))return;
    const matches=v=>walkSlug(v.name)===slug;
    const old=issued.places.find(matches);
    const legacy=model.correspondence||{};
    const alias=Object.keys(legacy).find(name=>walkSlug(legacy[name])===slug);
    const view=nav.places.find(matches)||(nav!==issued&&old&&counterpart(old,nav))||nav.places.find(v=>v.name===alias);
    if(view){stop();visit(view,false);}
  }
  const linkedView=()=>compare.route(location.hash.slice(1));
  addEventListener('hashchange',linkedView);
  resize();orbitAt(-1,true);linkedView();render();
  $('cover').style.opacity=0;
  setTimeout(()=>$('cover').hidden=true,500);
  requestAnimationFrame(tick);
}
try{start();}catch(e){
  console.error(e);
  $('fallbackFiles').hidden=false;
  $('cover').querySelector('p').textContent='The 3D tour could not start. Open this file in a recent Safari or Chrome browser with WebGL 2 enabled.';
}

library({svg,suspend:()=>suspend()});
