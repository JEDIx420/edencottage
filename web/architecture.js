import {entrances,roomMirrors} from './fittings.js';
import {blackoutCurtains} from './curtains.js';
import {createFlock} from './flock.js';
import * as T from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {plantGarden,random,resetSeed} from './garden.js';
const v=(...p)=>new T.Vector3(...p),rad=Math.PI/180;

function shape(o){
  if(o.kind==='poly'){
    const points=o.pts.map(([x,y])=>new T.Vector2(x,-y));
    return new T.ExtrudeGeometry(new T.Shape(points),{depth:o.h,bevelEnabled:false}).rotateX(-Math.PI/2).translate(0,o.z,0);
  }
  const [x,y,z]=o.center,[w,d,h]=o.size,minimum=Math.min(...o.size);
  const furniture=o.category==='furniture';
  let g;
  if(o.kind==='ball'&&o.group==='Sofa')g=new RoundedBoxGeometry(w,h,d,3,.115).rotateZ(.15).rotateX(.14);
  else if(o.kind==='ball')g=new T.SphereGeometry(.5,16,10).scale(w,h,d);
  else if(o.kind==='cyl')g=new T.CylinderGeometry(.5,.5,1,20).scale(w,h,d);
  else if(minimum>.051&&o.mat!=='glass'&&(furniture||o.category==='slab'||o.category==='detail'))
    g=new RoundedBoxGeometry(w,h,d,1,Math.min(minimum*(furniture?.14:.055),furniture?.047:.014));
  else g=new T.BoxGeometry(w,h,d);
  if(o.roll)g.rotateZ(rad*o.roll);
  return g.rotateX(rad*(o.tilt||0)).rotateY(-rad*(o.angle||0)).translate(x,z,y);
}

// A mipmapped occupancy field provides contact shadows along floors and corners
// even on low-power devices. Re-bake only when a storey is lifted off.
function occupancy(){
  const nx=256,ny=128,nz=256;
  const voxels=new Uint8Array(nx*ny*nz),tex=new T.Data3DTexture(voxels,nx,ny,nz);
  tex.format=T.RedFormat;
  tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;
  tex.generateMipmaps=true;
  const index=(x,n,m=0)=>Math.max(0,Math.min(n,Math.round(12*(x+m))));
  const cache=[];
  function capture(o){
    if(!o.center||o.kind!=='box'||o.mat==='glass'||['door','gate'].includes(o.category)||o.angle||Math.max(...o.size)<.11)return;
    const [x,y,z]=o.center,[w,d,h]=o.size;
    const a=index(x-w/2,nx,4),b=index(x+w/2,nx,4),c=index(z-h/2,ny,.5),e=index(z+h/2,ny,.5),f=index(y-d/2,nz,4),g=index(y+d/2,nz,4);
    if(b>a&&e>c&&g>f)cache.push([a,b,c,e,f,g,o.level]);
  }
  function bake(cut){
    voxels.fill(0);
    for(const [a,b,c,e,f,g,level] of cache)if(level<=cut)for(let j=f;j<g;j++)for(let i=c;i<e;i++){
      const k=(j*ny+i)*nx;
      voxels.fill(255,k+a,k+b);
    }
    tex.needsUpdate=true;
  }
  return {tex,capture,bake};
}
function noiseTexture(){
  const data=new Uint8Array(256*256*4);
  for(let i=0;i<data.length;i++)data[i]=random()*256;
  const tex=new T.DataTexture(data,256,256,T.RGBAFormat);
  tex.wrapS=tex.wrapT=T.RepeatWrapping;
  tex.generateMipmaps=true;
  tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;
  tex.needsUpdate=true;
  return tex;
}
function finish(o){
  const s=o.mat.toLowerCase();
  if(s==='glow')return 5;
  if(o.name==='Floor slab')return s==='porcelain'?7:2;
  if((o.group==='Sofa'||o.group==='Bed'||o.group==='Rug')&&s!=='walnut'&&s!=='teak')return 6;
  if(/teak|oak|walnut|timber|wood|veneer|bamboo/.test(s))return 1;
  if(/tile|porcelain|floor|pav|marble/.test(s))return 2;
  if(/grass|lawn|greenery|soil|earth|asphalt|road/.test(s))return 3;
  if(/stone|granite|laterite|brick|basalt|slate/.test(s))return 4;
  if(/fabric|linen|rug|wool|cotton|canvas/.test(s))return 6;
  return 0;
}
function surface(volume,noise){
  const mat=new T.MeshLambertMaterial({vertexColors:true});
  mat.onBeforeCompile=shader=>{
    shader.uniforms.volume={value:volume};shader.uniforms.noiseTex={value:noise};
    const vary='varying vec3 pt; varying vec3 face; varying float style;\n';
    shader.vertexShader=vary+'attribute float finish;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npt=position;face=normal;style=finish;');
    shader.fragmentShader=vary+`
      uniform highp sampler3D volume;
      uniform sampler2D noiseTex;
      float noiseAt(vec2 uv){return texture2D(noiseTex,uv/256.0).r-.5;}
      float joint(vec2 uv){
        vec2 cell=abs(fract(uv)-.5);
        vec2 aa=min(fwidth(uv),vec2(.15));
        vec2 mask=smoothstep(.495-aa,.5+aa,cell);
        return max(mask.x,mask.y);
      }
    `+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 n=normalize(face);
      vec2 uv=abs(n.y)>.65?pt.xz:vec2(abs(n.z)>.65?pt.x:pt.z,pt.y);
      float k=noiseAt(uv*230.)*.062+noiseAt(uv*14.)*.025;
      if(style==1.){
        float grain=uv.x+.009*noiseAt(uv*2.)+.004*sin(uv.y*4.);
        k+=.26*noiseAt(vec2(grain*160.,uv.y*4.))+.16*noiseAt(vec2(74.*grain,2.*uv.y));
      } else if(style==2.){
        if(n.y>.86)k+=.036*noiseAt(floor(uv/.9)+.5)-.15*joint(uv/.9)+.018*noiseAt(uv*3.);
      } else if(style==7.){
        if(n.y<-.85){
          diffuseColor.rgb=vec3(1.,.946,.863);
          k*=.08;
        }else{
          vec2 grain=uv+floor(uv/1.2)*.61;
          float line=grain.x+grain.y*.61+.22*noiseAt(grain*2.)+.034*noiseAt(grain*14.);
          k=.015*noiseAt(grain*7.)-.029*exp(-42.*abs(sin(6.*line)))-.101*joint(uv/1.2);
        }
      } else if(style==3.){
        k+=.26*noiseAt(uv*83.)+.2*noiseAt(uv*3.)+.12*noiseAt(uv*.72);
      } else if(style==4.){
        vec2 grid=uv/vec2(.62,.305);
        grid.x+=.5*mod(floor(grid.y),2.);
        k+=.19*noiseAt(floor(grid)+.5)-.32*joint(grid)+.23*noiseAt(uv*26.)+.27*noiseAt(uv*114.);
      } else if(style==6.){
        k+=.22*noiseAt(uv*199.);
      }
      diffuseColor.rgb*=1.+k;
    `).replace('#include <opaque_fragment>',`
      vec3 c=(pt+vec3(4.,.5,4.))*12.;
      vec3 dims=vec3(256.,128.,256.);
      float contact=textureLod(volume,(c+n*1.36)/dims,1.).r;
      float nearAO=textureLod(volume,(c+n*2.7)/dims,2.).r;
      float farAO=textureLod(volume,(c+n*5.4)/dims,3.).r;
      float ao=max(.30,1.-.80*contact-.61*nearAO-.56*farAO);
      outgoingLight*=ao;
      if(style==6.)outgoingLight+=.018*vec3(.96,.84,.77);
      if(style==1.)outgoingLight*=vec3(.92,.83,.79);
      if(style==5.)outgoingLight=vec3(3.,1.72,.72);
      #include <opaque_fragment>
    `);
  };
  return mat;
}
function glazing(){
  const mat=new T.MeshPhongMaterial({color:0x94bbc2,specular:0x708c96,shininess:40,transparent:true,opacity:.33,depthWrite:false});
  mat.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 dir=normalize(vViewPosition);
      float edge=pow(1.-abs(dot(dir,normal)),3.);
      vec3 r=inverseTransformDirection(reflect(-dir,normal),viewMatrix);
      vec3 sky=mix(vec3(.06,.115,.08),vec3(.7,.92,1.),smoothstep(-.17,.35,r.y));
      outgoingLight=mix(outgoingLight,sky,.53+.37*edge);
      diffuseColor.a+=.36*edge;
      #include <opaque_fragment>
    `);
  };
  return mat;
}
function skyDome(noise){
  return new T.Mesh(new T.SphereGeometry(105,32,20),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms:{noiseTex:{value:noise}},
    // Centre the sky on the viewer, including distant plan and portrait cameras.
    vertexShader:'varying vec3 pos;void main(){pos=position;gl_Position=(projectionMatrix*vec4(mat3(viewMatrix)*position,1.)).xyww;}',
    fragmentShader:`
      varying vec3 pos;uniform sampler2D noiseTex;
      void main(){
        vec3 r=normalize(pos);
        vec2 q=r.xz/max(.05,r.y+.05)*.015;
        float cloud=.5*texture2D(noiseTex,q).x+.27*texture2D(noiseTex,q*2.5).x+.15*texture2D(noiseTex,q*6.).x+.08*texture2D(noiseTex,q*16.).x;
        vec3 sky=mix(vec3(.87,.90,.84),vec3(.18,.52,.77),smoothstep(-.05,.68,pow(max(0.,r.y),.72)));
        sky=mix(sky,vec3(1.,.995,.97),.64*smoothstep(.5,.83,cloud));
        gl_FragColor=vec4(sky,1.);
        #include <colorspace_fragment>
      }
    `
  }));
}
export function assemble(renderer,scene,model){
  // Both revisions use the same procedural sky, textures and planting.
  resetSeed();
  const field=occupancy(),noise=noiseTexture(),solid=surface(field.tex,noise),glass=glazing();
  const bins=new Map(),meshes=[];
  const settings=[
    {name:'Guitar stand',level:0,kind:'box',category:'furniture',mat:'walnut',center:[6.407,1.96,.047],size:[.26,.223,.094]},
    {name:'Guitar stand',level:0,kind:'box',category:'furniture',mat:'walnut',center:[6.407,2.083,.33],size:[.045,.041,.65]}
  ];
  for(const x of [6.31,6.95,7.59])for(const sign of [-1,1]){
    const y=9.14+.265*sign;
    for(const [mat,size,z,dx,dy,kind] of [
      ['sand',[.46,.31,.007],.786,0,0,'box'],['pearl',[.243,.243,.017],.8,0,0,'cyl'],
      ['ivory',[.18,.18,.01],.811,0,0,'cyl'],['glass',[.068,.068,.13],.85,.167,-.112*sign,'cyl'],
      ['metal',[.013,.142,.012],.80,-.159,0,'box'],['metal',[.014,.128,.012],.80,.158,.041*sign,'box']
    ])settings.push({level:0,name:'Place setting',category:'furniture',kind,center:[x+dx,y+dy,z],size,mat});
  }
  for(const o of model.site.courts?model.objects:[...model.objects,...settings]){
    if(o.name==='Chicken')continue;
    field.capture(o);
    const wire=['Run mesh','Overhead mesh'].includes(o.name);
    const portal=model.portals?.[o.hinge],motor=o.motor||0;
    const door=!portal&&!motor&&(o.category==='door'||o.name==='Vehicle gate');
    const retractable=!!model.portals&&o.name==='Projector screen';
    const pane=o.mat==='glass'||o.mat==='frost';
    const key=[o.level,door,pane,o.mat==='frost',wire,o.slide||0,o.hinge,motor,retractable].join('-');
    if(!bins.has(key))bins.set(key,{level:o.level,door,pane,wire,portal,motor,retractable,slide:o.slide||0,frost:o.mat==='frost',geos:[]});
    let g=shape(o);
    if(portal)g.translate(-portal.pivot[0],0,-portal.pivot[1]);
    if(g.index)g=g.toNonIndexed();
    g.deleteAttribute('uv');
    const n=g.attributes.position.count,colour=new T.Color(model.materials[o.mat]||'#dddddd');
    const rgb=new Float32Array(n*3);
    for(let j=0;j<n;j++)colour.toArray(rgb,j*3);
    g.setAttribute('color',new T.BufferAttribute(rgb,3));
    g.setAttribute('finish',new T.BufferAttribute(new Float32Array(n).fill(finish(o)),1));
    bins.get(key).geos.push(g);
  }
  const satin=new T.MeshLambertMaterial({color:0xe0e9e3,opacity:.76,transparent:true,depthWrite:false});
  const meshWire=new T.MeshBasicMaterial({color:0x29322e,transparent:true,opacity:.235,depthWrite:false});
  for(const {level,door,pane,wire,slide,portal,motor,retractable,frost,geos} of bins.values()){
    const mesh=new T.Mesh(mergeGeometries(geos),wire?meshWire:frost?satin:pane?glass:solid);
    mesh.castShadow=mesh.receiveShadow=!pane;
    if(portal)mesh.position.set(portal.pivot[0],0,portal.pivot[1]);
    scene.add(mesh);
    meshes.push({mesh,level,door,slide,portal,motor,retractable});
  }
  bins.clear();
  const cx=model.width/2,cz=model.depth/2;
  const sky=skyDome(noise);
  sky.frustumCulled=false;
  scene.add(sky);
  scene.fog=new T.FogExp2(0xdbe6df,.014);
  const groundLevel=(model.objects.find(o=>o.category==='site'&&o.kind==='poly')?.z??-.53)-.04;
  const ground=new T.Mesh(new T.PlaneGeometry(175,175),new T.MeshLambertMaterial({color:'#6f8051'}));
  ground.rotation.x=-Math.PI/2;ground.position.set(cx,groundLevel,cz);
  ground.receiveShadow=true;scene.add(ground);
  // Continue the lane off the surveyed diagram in the presentation backdrop.
  if(model.road?.length===4){
    const [a,b,c]=model.road;
    const mat=new T.MeshLambertMaterial({color:model.materials.road});
    for(const y of model.site?.laneEndsSouth?[a[1]-24]:[a[1]-24,c[1]+24]){
      const lane=new T.Mesh(new T.BoxGeometry(b[0]-a[0],.31,48),mat);
      lane.position.set((a[0]+b[0])/2,-.605,y);lane.receiveShadow=true;
      scene.add(lane);
    }
  }
  const plants=plantGarden(scene,model,groundLevel);
  const sun=new T.DirectionalLight(0xffedcf,3.08);
  sun.position.set(cx+10,18,cz-13);sun.target.position.set(cx,2.7,cz);
  sun.castShadow=true;
  const size=innerWidth>820?2048:1536;
  sun.shadow.mapSize.set(size,size);
  Object.assign(sun.shadow.camera,{left:-13,right:13,bottom:-13,top:13,near:1,far:46});
  sun.shadow.normalBias=.023;sun.shadow.bias=-.00015;
  const ambient=new T.HemisphereLight(0xe2efff,0xffe3c0,1.94);
  const fill=new T.DirectionalLight(0xffefdf,.42);fill.position.set(-8,5,9);
  scene.add(sun,sun.target,ambient,fill);
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate=false;
  renderer.toneMapping=T.NeutralToneMapping;
  const setCurtains=blackoutCurtains(scene,model);
  const doors=entrances(model,meshes),mirrors=roomMirrors(scene,model);
  const moving=meshes.filter(part=>part.slide);
  let current,previous;
  function display(floor,walk,drawn=false,player,preview=0){
    if(doors(walk,player,preview))renderer.shadowMap.needsUpdate=true;
    mirrors(walk,player);
    if(moving.length){
      const [x,a,b]=model.site.diningSlider;
      const distance=walk&&player.level===0?
        Math.hypot(player.x-x,Math.max(a-player.y,0,player.y-b)):Infinity;
      const opening=1-T.MathUtils.smoothstep(distance,.6,1.52);
      if(previous!==opening){
        for(const {mesh,slide} of moving)mesh.position.z=slide*opening;
        renderer.shadowMap.needsUpdate=true;
        previous=opening;
      }
    }
    const cut=walk||floor===-1?3:floor;
    const cinema=walk&&player.preset?.name==='Cinema';
    const key=[cut,walk,drawn,cinema].join('_');
    if(current===key)return;
    current=key;
    setCurtains(cut,drawn);
    for(const {mesh,level,door,retractable} of meshes)mesh.visible=level<=cut&&!(walk&&door)&&(!retractable||cinema);
    plants.landscape.forEach((group,floor)=>group.visible=floor<=cut);
    plants.border.visible=cut===3;
    field.bake(cut);
    ambient.intensity=walk?2.62:cut===3?1.94:2.23;
    renderer.shadowMap.needsUpdate=true;
  }
  display.flock=createFlock(scene,model);
  return display;
}
