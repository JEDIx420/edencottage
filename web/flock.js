// Animate the same five colourways as the drawing model. Metres, ground at -0.423.
// Each elliptical route is inside the run and clear of the shelter and ramp.
import * as T from 'three';
export function createFlock(scene,model){
  const parts=model.objects.filter(o=>o.name==='Chicken');
  const paths=[
    [2.46,26.27,.58,.28,0], [3.71,26.76,.39,.39,3.4],
    [4.68,26.36,.25,.44,1.04],[4.45,28.26,.48,.73,2.6],[2.07,27.62,.29,.56,1.6]
  ];
  const green=new T.Group();
  scene.add(green);
  const count=paths.length,balls=new T.InstancedMesh(new T.SphereGeometry(1,14,10),
    new T.MeshLambertMaterial(),count*32);
  balls.frustumCulled=false;
  balls.instanceMatrix.setUsage(T.DynamicDrawUsage);
  green.add(balls);
  const shade=new T.InstancedMesh(new T.CircleGeometry(1,18).rotateX(-Math.PI/2),
    new T.MeshBasicMaterial({color:'#392819',transparent:true,opacity:.24,depthWrite:false}),count);
  shade.frustumCulled=false;
  green.add(shade);
  const body=new T.Object3D(),head=new T.Object3D(),piece=new T.Object3D();
  const matrix=new T.Matrix4(),colour=new T.Color();
  const birds=paths.map(([x,y,w,d,start],i)=>{
    const feather=parts[i*18+6];
    return {x,y,w,d,start,coat:feather.mat,tail:parts[i*18+7].mat,scale:feather.size[2]/.26};
  });
  let id,initial=true;
  function part(m,x,y,z,a,b,c,tilt=0,parent=body){
    piece.position.set(x,y,z);
    piece.scale.set(a,b,c);
    piece.rotation.z=tilt;
    piece.updateMatrix();
    balls.setMatrixAt(id,matrix.multiplyMatrices(parent.matrix,piece.matrix));
    if(initial)balls.setColorAt(id,colour.set(model.materials[m]));
    id++;
  }
  function frame(t){
    id=0;
    birds.forEach(({x,y,w,d,start,coat,tail,scale},i)=>{
      const period=6.5+i*.4,clock=t/period+start,phase=clock%1;
      const walk=Math.min(1,phase/.64);
      const angle=start+1.44*(Math.floor(clock)+walk*walk*(3-2*walk));
      const stride=Math.sin(walk*Math.PI),step=Math.sin(walk*8*Math.PI)*stride;
      const peck=phase>.65?Math.sin((phase-.65)*Math.PI/.35)**2*(.88+.12*Math.cos(phase*56)):0;
      const px=x+w*Math.cos(angle),py=y+d*Math.sin(angle);
      shade.setMatrixAt(i,matrix.makeScale(.22*scale,1,.153*scale).setPosition(px,-.419,py));
      body.position.set(px,-.42,py);
      body.rotation.y=-Math.atan2(d*Math.cos(angle),-w*Math.sin(angle))+.05*step;
      body.scale.setScalar(scale);body.updateMatrix();
      const b=.214+.014*Math.abs(step)-.03*peck;
      part(coat,0,b,0,.184,.136,.129,-.32*peck);
      for(const k of [-1,1]){
        part(tail,-.033,b+.004,k*.098,.15,.087,.041,.16-.32*peck);
        part(coat,-.013,b+.023,k*.127,.09,.049,.019,.1-.32*peck);
        for(let j=0;j<3;j++)part(tail,-.166-.011*j,b+.135-.032*j+peck*.042,k*(.016+j*.013),.128,.032,.025,-.9+.19*j);
        const foot=.054*k*step,rise=.039*Math.max(0,step*k);
        part('amber',foot/2,.089+rise,k*.046,.012,.09,.012,foot*4);
        for(const j of [-1,1])part('amber',foot+.027,.012+rise,k*.046+j*.012,.049,.011,.009);
      }
      head.position.set(.102,b+.028,0);head.rotation.z=-1.99*peck+.065*step;
      head.updateMatrix();head.matrix.premultiply(body.matrix);
      part(coat,.033,.065,0,.082,.125,.079,-.29,head);
      part(coat,.069,.166,0,.077,.074,.067,0,head);
      for(const k of [-1,1]){
        part('night',.098,.177,k*.059,.012,.012,.008,0,head);
        part('pearl',.102,.181,k*.065,.004,.004,.002,0,head);
      }
      part('amber',.147,.15,0,.054,.021,.027,-.17,head);
      part('rust',.113,.114,0,.023,.037,.021,0,head);
      for(let j=0;j<3;j++)part('rust',.025+j*.037,.234,0,.027,.028+.011*(j%2),.017,0,head);
    });
    balls.count=id;balls.instanceMatrix.needsUpdate=true;shade.instanceMatrix.needsUpdate=true;
    initial=false;
  }
  frame(0);
  let time=0;
  return now=>{
    if(!green.visible||now-time<50)return false;
    frame(now*.001);time=now;return true;
  };
}
