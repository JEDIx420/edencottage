/* Rebuild the standalone, network-independent tour from the design export. */
import {build} from 'esbuild';
import {readFileSync,writeFileSync,readdirSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const read=path=>readFileSync(path,'utf8');
const scene=JSON.parse(read('../output/house/scene.json'));
const files='../docs/files/';
const sizes=Object.fromEntries(readdirSync(files).filter(name=>/^[A-Za-z0-9-]+\.(pdf|jpg|zip|ifc|dxf)$/.test(name)).map(name=>[name,statSync(files+name).size]));
// Load the PDF writer on demand when a reviewer requests a marked copy.
const licenses=['pdf-lib/LICENSE.md','@pdf-lib/standard-fonts/LICENSE.md','@pdf-lib/upng/LICENSE',
  'pako/LICENSE','tslib/LICENSE.txt','tslib/CopyrightNotice.txt'].map(name=>read('node_modules/'+name)).join('\n');
await build({entryPoints:['review-pdf.js'],bundle:true,outfile:'../docs/review-pdf.js',
  format:'esm',minify:true,target:'es2020',legalComments:'inline',footer:{js:'/*\n'+licenses.replaceAll('*/','* /')+'\n*/'}});
const bundled=await build({entryPoints:['app.js'],bundle:true,write:false,minify:true,format:'iife',target:'es2020',legalComments:'inline',define:{'__FILE_SIZES__':JSON.stringify(sizes),'__EDEN_SCENE__':JSON.stringify(scene)}});
const font=(dir,name)=>readFileSync('node_modules/'+dir+'/files/'+name+'.woff2').toString('base64');
const notices=['three','@fontsource-variable/manrope','@fontsource/cormorant-garamond'].map(pkg=>read('node_modules/'+pkg+'/LICENSE')).join('\n').replace(/--/g,'- -');
const output=read('index.template.html')
.replace('<!-- LIBRARY -->',()=>read('library.html'))
.replace('/* STYLE */',()=>read('style.css')+'\n'+read('library.css'))
.replace('@@MANROPE@@',font('@fontsource-variable/manrope','manrope-latin-wght-normal'))
.replace('@@GARAMOND@@',font('@fontsource/cormorant-garamond','cormorant-garamond-latin-600-normal'))
.replace('/* SCRIPT */',()=>bundled.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'));
writeFileSync('../output/house/index.html',output+'\n<!--\n'+notices+'\n-->\n');
console.log('Built self-contained Eden Cottage tour, '+(output.length/1024/1024).toFixed(2)+' MB.');
// GitHub Pages publishes the main branch's docs folder. Keep the offline and hosted copies identical.
const fs=await import('node:fs');
fs.mkdirSync('../docs',{recursive:true});
fs.copyFileSync('../output/house/index.html','../docs/index.html');
