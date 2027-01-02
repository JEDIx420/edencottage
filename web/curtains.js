import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

// Prepare both positions once. Batch by storey so even a small phone only
// draws one extra mesh per visible floor. The issued scene has no tracks.
export function blackoutCurtains(scene,model){
  if(!model.curtains?.length)return ()=>{};
  const material=new T.MeshStandardMaterial({color:model.materials.drape,
    roughness:1,side:T.DoubleSide,vertexColors:true});
  const batches=[];
  for(const [level,z] of model.heights.entries())for(const closed of [false,true]){
    const panels=[];
    for(const opening of model.curtains){
      if(opening.level!==level)continue;
      const {x,y,top,bottom,width,horizontal,blind}=opening;
      const height=blind&&!closed?.185:top-bottom;
      const span=blind?width:closed?width/2+.008:Math.min(width*.16,.345);
      const folds=Math.max(4,Math.round(width*2.7));
      for(const side of blind?[0]:[-1,1]){
        const geo=new T.PlaneGeometry(span,height,blind?1:folds*10,8);
        const pos=geo.attributes.position,uv=geo.attributes.uv;
        const colors=[];
        for(let i=0;i<pos.count;i++){
          const u=uv.getX(i),v=uv.getY(i);
          const angle=u*folds*2*Math.PI+(1-v)*.33;
          const wave=blind?0:Math.sin(angle);
          const depth=wave*(closed?.024:.038)*(1.09-.25*v);
          pos.setZ(i,depth);
          // A woven edge, a bottom hem and deeper shadows within the gathers.
          const tone=v===0||v===1||u===0||u===1?.69:1-.15*Math.cos(angle);
          colors.push(tone,tone,tone);
        }
        geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
        geo.computeVertexNormals();
        geo.translate(side*(width-span)/2,0,side*.001);
        if(!horizontal)geo.rotateY(-Math.PI/2);
        geo.translate(x,z+top-height/2,y);
        panels.push(geo);
      }
    }
    if(!panels.length)continue;
    const mesh=new T.Mesh(mergeGeometries(panels),material);
    mesh.castShadow=mesh.receiveShadow=true;
    scene.add(mesh);
    batches.push({level,closed,mesh});
  }
  return (cut,drawn)=>{
    for(const {mesh,level,closed} of batches)mesh.visible=level<=cut&&drawn===closed;
  };
}
