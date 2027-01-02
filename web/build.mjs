/* Rebuild the standalone, network-independent tour from the design export. */
import {build} from 'esbuild';
import {buildFrontage} from './frontage.mjs';
import {buildAirflow} from './airflow.mjs';
import {readFileSync,writeFileSync,readdirSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {navigation,walkSlug} from './navigation.js';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const read=path=>readFileSync(path,'utf8');
const scene=JSON.parse(read('../vincy/scene.json'));
// The historic R03 export is an immutable input for the courtyard generator.
function reference(file,digest){
  const raw=read('../vincy/r03/'+file).replaceAll('\r\n','\n');
  if(createHash('sha256').update(raw).digest('hex')!==digest)
    throw new Error('The pinned R03 '+file+' changed. Restore it from the issued revision.');
  return JSON.parse(raw);
}
reference('scene.json','c3f18b3c67db234fb2025d9438c18d9a22f6f6aa44f54c51a5cfbdec29ecd6f9');
reference('offsets.json','e36467de25eb567f66ee0dcb89cba1daf5ced714006c3c0a7812c36db4ddc00a');
const accepted=file=>JSON.parse(read('../vincy/accepted/'+file));
const baseline=accepted('scene.json'),offsets=accepted('offsets.json'),approved=accepted('changes.json');
const revision=baseline.revision;
if(!/^V[0-9]{2,}$/.test(revision))throw new Error('Invalid accepted revision');
if(JSON.stringify(baseline)!==JSON.stringify(JSON.parse(read('../output/house/scene.json'))))
  throw new Error('The published scene does not match the agreed snapshot. Restore it from vincy/accepted/.');
const workingOffsets=JSON.parse(read('../vincy/offsets.json'));
const distinct=JSON.stringify(scene)!==JSON.stringify(baseline) ||
  JSON.stringify(workingOffsets)!==JSON.stringify(offsets);
const changes=JSON.parse(read('../vincy/changes.json'));
const targets=new Set(['exterior','solar','site','ground','first','roof','xray','offsets','rooms',
  ...navigation(structuredClone(baseline)).places.map(p=>walkSlug(p.name)),
  ...navigation(structuredClone(scene)).places.map(p=>walkSlug(p.name))]);
// Retired places in the accepted change history use the same aliases as goTo().
for(const [current,former] of Object.entries(baseline.correspondence||{})){
  if(targets.has(walkSlug(current)))targets.add(walkSlug(former));
}
if(!Array.isArray(changes)||changes.some(c=>!c||typeof c.title!=='string'||!c.title.trim()||
  typeof c.detail!=='string'||!c.detail.trim()||!targets.has(c.view)))
  throw new Error('Each entry in vincy/changes.json needs a title, detail and valid tour view.');
const pending=changes.filter(c=>!approved.some(prev=>prev.title===c.title&&prev.detail===c.detail&&prev.view===c.view));
const airflow=distinct && baseline.revision==='V04' && scene.ventilation;
if(airflow)buildAirflow(scene,baseline);
const frontage=distinct&&baseline.revision==='V04'&&scene.revision==='V06';
if(frontage)buildFrontage(scene,baseline);
const files='../docs/current/';
const release={__FRONTAGE__:JSON.stringify(frontage),__REVISION__:JSON.stringify(revision),__AIRFLOW__:JSON.stringify(!!airflow)};
const sizes=Object.fromEntries(readdirSync(files).filter(name=>/^[A-Za-z0-9-]+\.(pdf|jpg|zip|ifc|dxf|glb|usdz)$/.test(name)).map(name=>[name,statSync(files+name).size]));
// Load the PDF writer on demand when a reviewer requests a marked copy.
const licenses=['pdf-lib/LICENSE.md','@pdf-lib/standard-fonts/LICENSE.md','@pdf-lib/upng/LICENSE',
  'pako/LICENSE','tslib/LICENSE.txt','tslib/CopyrightNotice.txt'].map(name=>read('node_modules/'+name)).join('\n');
await build({entryPoints:['review-pdf.js'],bundle:true,outfile:files+'review-pdf.js',define:release,
  format:'esm',minify:true,target:'es2020',legalComments:'inline',footer:{js:'/*\n'+licenses.replaceAll('*/','* /')+'\n*/'}});
const bundled=await build({entryPoints:['app.js'],bundle:true,write:false,minify:true,format:'iife',target:'es2020',legalComments:'inline',define:{
  ...release,__ACCEPTED__:JSON.stringify(approved),__FILE_SIZES__:JSON.stringify(sizes),__EDEN_SCENE__:JSON.stringify(baseline),
  __VINCY__:JSON.stringify(distinct?{model:scene,offsets:workingOffsets}:null),__CHANGES__:JSON.stringify(pending)
}});
const font=(dir,name)=>readFileSync('node_modules/'+dir+'/files/'+name+'.woff2').toString('base64');
const notices=['three','@fontsource-variable/manrope','@fontsource/cormorant-garamond'].map(pkg=>read('node_modules/'+pkg+'/LICENSE')).join('\n').replace(/--/g,'- -');
const output=read('index.template.html')
.replace('<!-- LIBRARY -->',()=>read('library.html'))
.replace('<!-- AIRFLOW -->',(frontage?'<a data-page="frontage/">V06 proposal · Garden and room sizes ↗</a>':'')+
  (airflow?'<a data-page="airflow/">'+scene.revision+' proposal · Airflow and storage ↗</a>':''))
.replace('@@PROPOSAL@@',distinct?'Vincy · '+scene.revision:'Vincy Design')
.replaceAll('@@REVISION@@',revision)
.replace('/* STYLE */',()=>read('style.css')+'\n'+read('library.css')+'\n'+read('comparison.css')+'\n'+read('utilities.css'))
.replace('@@MANROPE@@',font('@fontsource-variable/manrope','manrope-latin-wght-normal'))
.replace('@@GARAMOND@@',font('@fontsource/cormorant-garamond','cormorant-garamond-latin-600-normal'))
.replace('/* SCRIPT */',()=>bundled.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'));
writeFileSync('../output/house/index.html',output+'\n<!--\n'+notices+'\n-->\n');
console.log('Built self-contained Eden Cottage tour, '+(output.length/1024/1024).toFixed(2)+' MB.');
// GitHub Pages publishes the main branch's docs folder. Keep the offline and hosted copies identical.
const fs=await import('node:fs');
fs.mkdirSync('../docs',{recursive:true});
fs.copyFileSync('../output/house/index.html','../docs/index.html');
