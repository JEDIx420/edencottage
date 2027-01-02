// Visual coordination only. Diameters, levels and terminal symbols are illustrative.
import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import data from '../output/house/services.json';

export const palette={power:'#c17800',cold:'#1063cd',hot:'#d82b4e',waste:'#773ab1',rain:'#007f74',ac:'#088cae',septic:'#94421d'};
export const systems=data.systems;
export const keys=systems.map(s=>s.id);
export const serviceMode=hidden=>keys.some(key=>!hidden.has(key));
const v=([x,y,z])=>new T.Vector3(x,z,y);
const cuts=[-10,3.10,6.40,16];
const roll=new T.Vector3(0,1,0);
const color=(color,opacity=1)=>new T.MeshBasicMaterial({color,transparent:true,opacity,depthWrite:opacity>=1});
function pipe(a,b,r){
  const vec=b.clone().sub(a),q=new T.Quaternion().setFromUnitVectors(roll,vec.clone().normalize());
  return new T.CylinderGeometry(r,r,vec.length(),9).applyQuaternion(q).translate(...a.clone().lerp(b,.5).toArray());
}
function slice(a,b,floor){
  const min=cuts[floor],max=cuts[floor+1],dy=b.y-a.y;
  if(Math.abs(dy)<1e-7)return a.y>=min&&a.y<max?[a,b]:null;
  const s=(min-a.y)/dy,t=(max-a.y)/dy;
  const lo=Math.max(0,Math.min(s,t)),hi=Math.min(1,Math.max(s,t));
  return hi>lo?[a.clone().lerp(b,lo),a.clone().lerp(b,hi)]:null;
}
function textSprite(text,ink){
  const c=document.createElement('canvas'),ctx=c.getContext('2d');
  c.width=512;c.height=96;
  ctx.fillStyle=ink;ctx.beginPath();ctx.roundRect(0,0,c.width,c.height,22);ctx.fill();
  ctx.fillStyle='#fff';ctx.font='bold 41px Arial';ctx.textAlign='center';ctx.fillText(text,256,63,475);
  const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;
  const s=new T.Sprite(new T.SpriteMaterial({map,depthTest:false,depthWrite:false}));
  s.renderOrder=82;s.scale.set(3.65,.68,1);
  return s;
}
export function utilities(scene){
  const groups=[];
  const add=(mesh,key,floor,order)=>{
    groups.push({mesh,key,floor});mesh.renderOrder=order;scene.add(mesh);return mesh;
  };
  const [x,y,z,u,w,h]=data.septic.bounds;
  const geom=new T.BoxGeometry(u-x,h-z,w-y).translate((u+x)/2,(h+z)/2,(w+y)/2);
  add(new T.Mesh(geom,color('#bc693a',.38)),'septic',0,24);
  add(new T.LineSegments(new T.EdgesGeometry(geom),new T.LineBasicMaterial({color:'#763411',transparent:true})),'septic',0,25);
  for(const p of data.septic.covers){
    const a=v(p);
    add(new T.Mesh(new T.CylinderGeometry(.31,.31,.17,32).translate(...a.toArray()),color('#82401f')),'septic',0,26);
    add(new T.Mesh(new T.CylinderGeometry(.24,.24,.018,32).translate(a.x,a.y+.09,a.z),color('#f0c99d')),'septic',0,27);
  }
  const label=add(textSprite('ST-01   /   Septic',palette.septic),'septic',0,82);
  label.position.set((x+u)/2,.78,y-.94);
  const tank=add(textSprite('Water reserve','#226568'),'tank',0,82);
  tank.position.set(1.75,.6,18);
  let built=false;
  function build(){
    for(const sys of systems)for(let floor=0;floor<3;floor++){
      const pieces=[],pins=[],key=sys.id,ink=palette[key];
      for(const r of sys.routes){
        const pts=r.points.map(v);
        for(let i=1;i<pts.length;i++){
          const edge=slice(pts[i-1],pts[i],floor);
          if(!edge)continue;
          const [a,b]=edge;
          pieces.push(pipe(a,b,key==='waste'?.048:.033));
        }
      }
      for(const n of sys.nodes){
        const a=v(n.at);
        if(a.y<cuts[floor]||a.y>=cuts[floor+1])continue;
        const large=['hub','access','vent'].includes(n.kind);
        const symbol=large?new T.BoxGeometry(.245,.245,.245):new T.SphereGeometry(.102,12,8);
        pins.push(symbol.translate(...a.toArray()));
      }
      for(const parts of [pieces,pins])if(parts.length){
        const g=mergeGeometries(parts);
        g.computeBoundingSphere();
        if(!Number.isFinite(g.boundingSphere.radius))throw new Error('Invalid '+key+' service geometry');
        add(new T.Mesh(g,color(ink)),key,floor,35);
        for(const p of parts)p.dispose();
      }
    }
    built=true;
  }
  return (cut,hidden)=>{
    const active=serviceMode(hidden);
    if(active&&!built)build();
    const visible=({key,floor})=>!hidden.has(key)&&(cut===-1||cut===floor||(!active&&floor===0));
    for(const item of groups)item.mesh.visible=visible(item);
    tank.visible&&=active&&cut<1;
    label.visible&&=cut<1;
  };
}
export function identify(cam,x,y,cut,hidden){
  // Pick in CSS pixels so tiny risers and outlets remain tappable on phones.
  const screen=p=>{
    const q=p.clone().project(cam);
    return new T.Vector2((q.x+1)*innerWidth/2,(1-q.y)*innerHeight/2);
  };
  let best=Infinity,hit;
  const pt=new T.Vector2(x,y);
  function test(a,b,label,key,node){
    if(cut>=0){
      const e=slice(a,b,cut);
      if(!e)return;
      [a,b]=e;
    }
    const p=screen(a),d=screen(b).sub(p),t=T.MathUtils.clamp(pt.clone().sub(p).dot(d)/(d.lengthSq()||1),0,1);
    const dist=p.addScaledVector(d,t).distanceTo(pt);
    const rank=dist-(node?5:0);
    if(dist<16&&rank<best){best=rank;hit={key,label};}
  }
  for(const {id,nodes,routes} of systems)if(!hidden.has(id)){
    for(const n of nodes)test(v(n.at),v(n.at),n.label,id,true);
    for(const r of routes)for(let i=1;i<r.points.length;i++)test(v(r.points[i-1]),v(r.points[i]),r.label,id,false);
  }
  if(!hidden.has('septic'))for(const p of data.septic.covers)test(v(p),v(p),'ST-01 · Inspection access','septic',true);
  return hit;
}

// Fit active service points and house together. This includes exterior runs
// beyond the carport that the normal architectural orbit leaves off screen.
export function networkFit(cut,hidden,aspect,width,height){
  const points=[];
  for(const {id,routes} of systems)if(!hidden.has(id))for(const r of routes){
    for(let i=1;i<r.points.length;i++){
      const a=v(r.points[i-1]),b=v(r.points[i]);
      points.push(...(cut<0?[a,b]:slice(a,b,cut)||[]));
    }
  }
  if(cut<1&&!hidden.has('septic'))points.push(v(data.septic.bounds),v(data.septic.bounds.slice(3)));
  const level=Math.max(cut,0);
  for(const x of [0,11.8])for(const y of [0,12.5])for(const z of [level*3.3,cut<0?9.6:(level+1)*3.3])points.push(v([x,y,z]));
  const center=new T.Box3().setFromPoints(points).getCenter(new T.Vector3());
  const azimuth=cut<0?2.33:0,pitch=cut<0?.54:Math.PI/2-.0001,fov=41;
  const forward=new T.Vector3(Math.sin(azimuth)*Math.cos(pitch),Math.sin(pitch),Math.cos(azimuth)*Math.cos(pitch));
  const right=new T.Vector3(Math.cos(azimuth),0,-Math.sin(azimuth)),up=forward.clone().cross(right);
  const tangent=Math.tan(fov*Math.PI/360);
  let distance=0;
  for(const point of points){
    const d=point.sub(center);
    distance=Math.max(distance,d.dot(forward)+Math.max(Math.abs(d.dot(right))/(aspect*width),Math.abs(d.dot(up))/height)/tangent);
  }
  return {x:center.x,y:center.z,z:center.y,azimuth,pitch,fov,distance:distance*1.06};
}
