import * as T from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';

// Progress belongs to the walk, never to the original revision. The distance
// is to the opening segment, not its centre, so either approach works.
export function openingProgress(span,person,near=.48,far=1.15){
  if(!person)return 0;
  const [a,b,c,d]=span;
  const dx=Math.max(a-person.x,0,person.x-c);
  const dy=Math.max(b-person.y,0,person.y-d);
  return 1-T.MathUtils.smoothstep(Math.hypot(dx,dy),near,far);
}

export function entrances(model,meshes){
  const doors=meshes.filter(o=>o.portal);
  const gates=meshes.filter(o=>o.motor);
  return (walk,person,preview)=>{
    let changed=false;
    for(const {mesh,portal} of doors){
      const wide=portal.angle===180;
      const progress=walk&&portal.level===person.level?
        (wide?openingProgress(portal.span,person,1.38,1.85):openingProgress(portal.span,person)):0;
      const angle=portal.turn*(portal.angle||90)*Math.PI/180*progress;
      if(mesh.rotation.y!==angle){
        mesh.rotation.y=angle;
        changed=true;
      }
    }
    if(gates.length){
      const [x,a,b,travel]=model.site.motorGate;
      const proximity=walk&&person.level===0?openingProgress([x,a,x,b],person,1.35,3.12):0;
      const slide=travel*Math.max(proximity,preview);
      for(const {mesh,motor} of gates){
        if(mesh.position.z!==motor*slide){
          mesh.position.z=motor*slide;
          changed=true;
        }
      }
    }
    return changed;
  };
}

// Only render a reflection while standing in the corresponding room.
// Keep a silver backing in the plan and limit the extra pass to one mirror.
export function roomMirrors(scene,model){
  if(!model.portals)return ()=>{};
  const mirrors=[];
  for(const panel of model.objects.filter(o=>o.mat==='mirror')){
    const [x,y,z]=panel.center,[w,d,h]=panel.size;
    const east=w<d;
    const rooms=model.rooms.filter(r=>{
      if(r.level!==panel.level)return false;
      const [a,b,c,f]=r.rect;
      return a<=x&&x<=c&&b<=y&&y<=f;
    }).sort((a,b)=>a.area-b.area);
    if(!rooms.length)continue;
    const surface=new Reflector(new T.PlaneGeometry(Math.max(w,d),h),{
      color:0x888986,textureWidth:384,textureHeight:512,clipBias:.001,multisample:0
    });
    // East wall vanities face west. West wardrobes face east.
    const sign=panel.name==='Wardrobe mirror'?1:-1;
    surface.position.set(x+(east?sign*(.003+w/2):0),z,y-(east?0:.003+d/2));
    surface.rotation.y=east?sign*Math.PI/2:Math.PI;
    surface.visible=false;
    scene.add(surface);
    mirrors.push({surface,room:rooms[0]});
  }
  return (walk,person)=>{
    const viewed=walk&&mirrors.find(({room})=>room.name===person.preset?.name);
    for(const {surface,room} of mirrors){
      const [a,b,c,d]=room.rect;
      surface.visible=walk&&person.level===room.level&&
        (viewed?room===viewed.room:a<person.x&&person.x<c&&b<person.y&&person.y<d);
    }
  };
}
