// Seeded procedural planting. Each patch is a single draw call, with a small set
// of instanced variations shared by the distant tree line and garden.
import * as T from 'three';
let seed=8027181;
export function resetSeed(){seed=8027181;}
export const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
const vec=(x,y,z)=>new T.Vector3(x,y,z), tau=2*Math.PI, rand=(lo,hi)=>lo+(hi-lo)*random();
const radial=(a,n=1)=>vec(n*Math.cos(a),0,n*Math.sin(a)), up=vec(0,1,0);
const palette=['#224435','#305437','#42652d','#58772c','#788f34','#9baf3b','#a5914c','#796450','#584937','#aaa08d'];
const add=(v,p,n)=>v.clone().addScaledVector(p,n);
class Patch{
  xyz=[];rgb=[];tri=[];
  point(p,tint,s){
    const c=new T.Color(palette[tint]).multiplyScalar(s);
    this.xyz.push(p.x,p.y,p.z);this.rgb.push(c.r,c.g,c.b);
    return this.xyz.length/3-1;
  }
  ribbon(rows,tint,shade=.9,wrap=false){
    const count=rows[0].length;
    rows.forEach((row,j)=>row.forEach((p,k)=>{
      const a=this.point(p,tint,shade*(.66+.48*j/(rows.length-1)));
      if(j&&(k||wrap)){
        const b=k?a-1:a+count-1;
        this.tri.push(a,b,b-count,a,b-count,a-count);
      }
    }));
  }
  branch(path,radii,tint=7,n=6){
    const tangent=path.at(-1).clone().sub(path[0]).normalize();
    const right=vec(1,0,0).cross(tangent).normalize(),front=tangent.clone().cross(right).normalize();
    this.ribbon(path.map((p,i)=>Array.from({length:n},(_,k)=>add(add(p,right,Math.sin(k*tau/n)*radii[i]),front,Math.cos(k*tau/n)*radii[i]))),tint,.86,true);
  }
  build(){
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(this.xyz,3));
    g.setAttribute('color',new T.Float32BufferAttribute(this.rgb,3));
    g.setIndex(this.tri);
    return g.computeVertexNormals(),g;
  }
}
function palm(small,upright=false){
  const p=new Patch(),path=[],radii=[],lean=radial(tau*random(),rand(.06,.18));
  if(upright)lean.multiplyScalar(.14);
  for(let i=0;i<=30;i++){
    const t=i/30,x=add(vec(0,.8*t,0),lean,Math.sin(1.5*t));
    const r=.013+.006*(1-t)**2+.009*Math.exp(-20*t);
    path.push(x,add(x,up,.002));radii.push(r,r+.001);
  }
  p.branch(path,radii,7,8);
  const n=small?12:20,teeth=small?13:26;
  for(let i=0;i<n;i++){
    const a=i*2.39996+rand(-.16,.16), t=(i+random())/n;
    const along=radial(a,rand(.23,.39)*(1-.8*t**4)),side=radial(a+Math.PI/2),rise=.055+.45*t,drop=rand(.26,.32)-.12*t;
    const base=add(path.at(-1),up,t*.035);
    const mid=s=>add(add(base,along,s),up,rise*s-drop*s*s);
    const segments=Array.from({length:10},(_,j)=>mid(j/9));
    p.branch(segments,segments.map((_,j)=>.004-.00038*j),5,4);
    const tint=1+Math.floor(rand(0,3)+1.1*t);
    for(let sideSign of [-1,1])for(let j=0;j<teeth;j++){
      const f=.06+.93*(j+random()*.72)/teeth,origin=mid(f),axis=mid(f+.02).sub(origin).normalize();
      const L=rand(.05,.083)*(.56+.52*Math.sin(2.95*f)),curl=rand(.24,.95),w=rand(.0038,.0065)*(small?1.8:1);
      const direction=side.clone().multiplyScalar(sideSign*.84).addScaledVector(axis,rand(.18,.73));
      p.ribbon([0,.52,1].map(v=>{
        const c=add(add(origin,direction,L*v),up,L*(v*.15-curl*v*v));
        return [add(c,axis,w*(1-v**3)),add(c,axis,-w*(1-v**3))];
      }),tint,rand(.76,1.25));
    }
  }
  return p.build();
}
function rosette(kind){
  const p=new Patch(),grass=kind==='grass',broad=kind==='tropical';
  const n=broad?21:grass?42:40;
  for(let i=0;i<n;i++){
    const a=2.39996*i+rand(-.3,.3),f=(i+random())/n;
    const side=radial(a+Math.PI/2),along=radial(a),root=radial(a,rand(0,.16)),lift=rand(.68,1.25)*(.63+.64*f);
    const length=rand(.4,.82)*(1-.76*f**2),droop=rand(.18,.54),w=rand(.6,1.15)*(broad?.115:grass?.021:.064);
    const twist=rand(-.6,.6),steps=broad?9:6;
    const profile=Array.from({length:steps},(_,j)=>{
      const t=j/(steps-1),h=w*Math.sin(Math.PI*t**(broad?1.55:.7))**.8;
      const c=add(add(root,up,lift*t-droop*t**3),along,length*(.55*t+.45*t*t));
      return [add(add(c,side,h),up,h*(twist-.44)),c,add(add(c,side,-h),up,h*(-twist-.44))];
    });
    p.ribbon(profile,Math.floor(rand(1,grass?6:5)),rand(.85,1.22));
  }
  return p.build();
}
// Short leafy sprays grow from successive nodes on each modelled culm.
function bamboo(){
  const p=new Patch();
  for(let i=0;i<4;i++){
    const axis=radial(i*2.40,rand(.34,.58)),side=axis.clone().cross(up).normalize();
    const rise=rand(.22,.41);
    const at=t=>add(axis.clone().multiplyScalar(t),up,rise*t-.16*t*t);
    p.branch([at(0),at(.5),at(1)],[.009,.005,.002],4,5);
    for(let j=0;j<9;j++){
      const base=at(.18+j*.095),along=add(axis.clone().multiplyScalar(rand(.28,.53)),side,(j%2?1:-1)*rand(.084,.18));
      const down=rand(.13,.32),cross=along.clone().cross(up).normalize();
      p.ribbon([0,.29,.58,.80,1].map(t=>{
        const mid=add(add(base,along,t),up,.088*t-down*t*t);
        const width=.024*Math.sin(t*Math.PI);
        return [add(mid,cross,width),add(mid,cross,-width)];
      }),Math.floor(rand(1,6)),rand(.88,1.32));
    }
  }
  return p.build();
}
function tree(){
  const p=new Patch(),Y=vec(0,.34,0);
  for(let i=0;i<15;i++){
    const root=add(radial(tau*random(),rand(.07,.32)),up,rand(.48,.84));
    p.branch([vec(0,0,0),Y,root],[.021,.012,.004],8);
    const size=rand(.15,.28),tint=Math.floor(rand(0,4));
    for(let j=0;j<145;j++){
      const diff=vec(rand(-1,1),rand(-1,1),rand(-1,1)).normalize().multiplyScalar(size*random()**.33);
      const pt=root.clone().add(diff),leaf=radial(tau*random(),rand(.027,.073)),edge=leaf.clone().cross(up).multiplyScalar(.68).addScaledVector(up,rand(-.03,.035));
      p.ribbon([[add(pt,leaf,-1),add(pt,edge,-1)],[add(pt,edge,1),add(pt,leaf,1)]],tint+(random()>.72?1:0),.88+diff.y*1.3);
    }
  }
  return p.build();
}
export function plantGarden(scene,model,grade){
  const border=new T.Group(),landscape=[0,1,2,3].map(()=>new T.Group());
  scene.add(border,...landscape);
  const parcels=new Map(),w=model.width/2,d=model.depth/2;
  const addPlant=(x,y,z,h,kind,back=false)=>{
    const floor=h>3?3:z>=6.5?2:z>=3.2?1:0;
    const k=kind+(back?'-back':'')+'-'+floor+'-'+Math.floor(random()*3);
    if(!parcels.has(k))parcels.set(k,{kind,back,floor,instances:[]});
    const rot=new T.Quaternion().setFromAxisAngle(up,tau*random());
    parcels.get(k).instances.push(new T.Matrix4().compose(vec(x,z,y),rot,vec(h,h,h)));
  };
  for(const {x,y,z,h,kind} of model.plants){
    // Show the tall shrubs as mature, small-canopy fruit trees in the tour.
    const orchard=kind==='shrub'&&h>2.5;
    addPlant(x,y,z,orchard?h*1.56:h,orchard?'tree':kind);
  }
  for(let i=0;i<78;i++){
    const a=tau*(i+random())/78;
    // Leave the entire tapering rear garden free of off-site scenery.
    const r=rand(24,39)+(Math.sin(a)>.78 ? 14 : 0);
    addPlant(w+r*Math.cos(a),d+r*Math.sin(a),grade-.06,rand(5,11),'tree',true);
    if(i%3===0)addPlant(w+r*Math.cos(a),d+r*Math.sin(a),grade-.06,rand(9,17),'palm',true);
  }
  const mat=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide});
  const grove=mat.clone();
  grove.onBeforeCompile=shader=>{
    // For a wide portrait framing the camera can sit inside the surrounding woods.
    // Draw trees on the far half of the site, never between the lens and the house.
    shader.vertexShader=shader.vertexShader.replace('#include <project_vertex>',`
      #include <project_vertex>
      vec2 centre=vec2(${w.toFixed(3)},${d.toFixed(3)});
      if(cameraPosition.y>48. || (distance(cameraPosition.xz,centre)>13. && dot(instanceMatrix[3].xz-centre,cameraPosition.xz-centre)>60.))
        gl_Position=vec4(2.,2.,2.,1.);
    `);
  };
  for(const {kind,instances,back,floor} of parcels.values()){
    const g=kind==='palm'?palm(back,!back&&!!model.site.courts):kind==='tree'?tree():kind==='bamboo'?bamboo():rosette(kind);
    const mesh=new T.InstancedMesh(g,back?grove:mat,instances.length);
    instances.forEach((m,i)=>mesh.setMatrixAt(i,m));
    mesh.castShadow=mesh.receiveShadow=!back;
    (back?border:landscape[floor]).add(mesh);
  }
  return {border,landscape};
}
