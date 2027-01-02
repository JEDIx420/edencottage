import {utilities,serviceMode} from './utilities.js';
import * as T from 'three';
import offsets from '../vincy/accepted/offsets.json';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
export function assembly(model,wallOffsets=offsets){
  const view=new T.Scene(),layers=[];
  view.background=new T.Color('#ebf0e9');
  const groups={
    wall:['#20756e',.125],slab:['#426078',.43],stair:['#c46228',.94],
    solar:['#967123',.87],tank:['#258896',.58],porch:['#686169',.44]
  };
  const grid=new T.GridHelper(48,48,0xa2b9b1,0xd8e2d9);
  grid.position.set(6,-.51,6);view.add(grid);
  const bins=new Map();
  for(const {category,name,kind,level,size,center,tilt} of model.objects){
    if(kind!=='box')continue;
    const layer=category==='wall'?'wall':name==='Floor slab'||name==='Stair pavilion roof'?'slab':
      ['Stair tread','Half landing'].includes(name)?'stair':
      ['PV module','Pergola post','PV cross rail','PV mounting rail'].includes(name)?'solar':
      ['Buried tank','Tank cover'].includes(name)?'tank':
      ['Carport post','Carport beam','Carport roof'].includes(name)?'porch':null;
    if(!layer)continue;
    const key=layer+level;
    if(!bins.has(key))bins.set(key,{layer,level,parts:[]});
    const [w,d,h]=size,[x,y,z]=center;
    bins.get(key).parts.push(new T.BoxGeometry(w,h,d).rotateX((tilt||0)*Math.PI/180).translate(x,z,y));
  }
  for(const {layer,level,parts} of bins.values()){
    const geometry=mergeGeometries(parts),[color,opacity]=groups[layer];
    const group=new T.Group();
    const mesh=new T.Mesh(geometry,new T.MeshBasicMaterial({color,transparent:true,opacity,depthWrite:false}));
    const lines=new T.LineSegments(new T.EdgesGeometry(geometry),new T.LineBasicMaterial({
      color:new T.Color(color).multiplyScalar(.63),transparent:true,opacity:layer==='wall'?.58:.87,depthWrite:false
    }));
    mesh.renderOrder=level+2;lines.renderOrder=level+7;
    group.add(mesh,lines);layers.push({layer,level,group,mesh,lines,opacity,lineAlpha:lines.material.opacity});view.add(group);
  }
  // A line marks where the upper centreline misses the wall footprint below.
  const accent=new T.MeshBasicMaterial({color:'#cd2546',depthTest:false,depthWrite:false,transparent:true,opacity:.93});
  for(const {level,a:[x,y],b:[u,v]} of wallOffsets){
    const group=new T.Mesh(new T.BoxGeometry(Math.abs(u-x)+.046,.085,Math.abs(v-y)+.046),accent);
    group.position.set((u+x)/2,model.heights[level]+.045,(v+y)/2);
    group.renderOrder=20;
    layers.push({group,level,layer:'offset'});view.add(group);
  }
  const boundary=new T.LineLoop(new T.BufferGeometry().setFromPoints(model.plot.map(([x,y])=>new T.Vector3(x,-.45,y))),
    new T.LineBasicMaterial({color:'#85988b'}));
  view.add(boundary);
  const update=model.revision===__REVISION__?utilities(view):null;
  grid.material.transparent=true;
  return (cut,hidden)=>{
    const active=update&&serviceMode(hidden);
    grid.material.opacity=active?.39:1;
    for(const {layer,level,group,mesh,lines,opacity,lineAlpha} of layers){
      group.visible=!hidden.has(layer)&&(cut<0||(active?Math.max(0,Math.min(2,level))===cut:level<=cut||cut===2));
      if(mesh){
        mesh.material.opacity=opacity*(active?.22:1);
        lines.material.opacity=lineAlpha*(active?.53:1);
      }
    }
    update?.(cut,hidden);
    return view;
  };
}
