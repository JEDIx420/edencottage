// Usage: node web/check-library.mjs [http://127.0.0.1:8341/] [--skip-large] [--skip-webkit]
// Uses fresh browser profiles. Only HTTP reads are allowed, including on a live site.
import assert from 'node:assert/strict';
import {existsSync, mkdirSync, readFileSync, readdirSync, statSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium, webkit} from 'playwright';
import {PDFDocument, PDFName} from 'pdf-lib';

const args=process.argv.slice(2);
const origin=new URL(args.find(a=>!a.startsWith('--'))||'http://127.0.0.1:8341/');
assert(['http:','https:'].includes(origin.protocol),'Pass an HTTP(S) URL to the served docs directory');
origin.hash='';
if(!origin.pathname.endsWith('/')&&!origin.pathname.endsWith('.html'))origin.pathname+='/';
const root=fileURLToPath(new URL('../',import.meta.url));
const files=join(root,'docs/current'),out=join(root,'tmp/house/library-tests');
mkdirSync(out,{recursive:true});
const expected=readdirSync(files).filter(f=>/\.(pdf|jpg|zip|ifc|dxf|glb|usdz)$/i.test(f)&&!['cover.jpg','Design-review-V03.pdf'].includes(f)).sort();
assert.equal(expected.length,25,'Expected 25 downloadable artifacts in docs/current');
const sheets=expected.filter(f=>f.endsWith('.jpg')).map(f=>f.slice(0,-4));
const first='Allow 150 mm clear at the entry.';
const revised='Allow 200 mm clear at the entry.';
const second='Window sill at 900 mm. ജനൽ';
const reviewer='Review test';

async function verifyDownloads(page){
  const links=await page.locator('#fileList a[data-file]').evaluateAll(nodes=>
    nodes.map(a=>({href:a.href,filename:a.dataset.file,download:a.hasAttribute('download')})));
  const unique=new Map();
  for(const {href,filename,download} of links){
    const url=new URL(href);
    const file=decodeURIComponent(url.pathname.split('/').at(-1));
    assert.equal(url.origin,origin.origin,'Unexpected external download '+url);
    assert.equal(url.pathname,new URL('current/'+file,origin).pathname,'Wrong file path '+url);
    if(filename)assert.equal(file,filename);
    if(download)unique.set(file,url);
  }
  assert.deepEqual([...unique.keys()].sort(),expected,'Downloads must cover every drawing and CAD artifact');
  const extra=await page.locator('#fileList [data-study]').evaluateAll(nodes=>nodes.map(a=>a.href));
  const studyNames=['index.html','index.html#gallery','index.html#rules','Takeoff-V03.csv','Design-review-V03.pdf'];
  assert.deepEqual(extra.sort(),studyNames.map(name=>new URL('current/'+name,origin).href).sort());
  for(const name of ['index.html','checks.html','Takeoff-V03.csv','Design-review-V03.pdf','Walls-V03.csv','Openings-V03.csv','Review.mp4']){
    unique.set(name,new URL('current/'+name+'?v=V03',origin));
  }
  let checked=0,bytes=0;
  for(const [file,url] of unique){
    const local=join(files,file),size=statSync(local).size;
    const head=args.includes('--skip-large')&&size>2*1024*1024;
    const response=await fetch(url,{method:head?'HEAD':'GET',signal:AbortSignal.timeout(60000)});
    assert.equal(response.status,200,file+' HTTP '+response.status);
    if(head){
      if(response.headers.has('content-length')&&!response.headers.has('content-encoding'))
        assert.equal(Number(response.headers.get('content-length')),size,file+' size');
      continue;
    }
    const reference=readFileSync(local);
    let position=0;
    for await(const chunk of response.body){
      assert(reference.subarray(position,position+chunk.length).equals(chunk),file+' differs near '+position);
      position+=chunk.length;
    }
    assert.equal(position,size,file+' incomplete');
    checked++;bytes+=position;
  }
  console.log('Verified '+checked+' files byte-for-byte ('+bytes+' bytes), '+(unique.size-checked)+' via HEAD.');
}

// Each of the two marked drawings must link to its own notes page and back.
async function verifyPDF(path,marks){
  const pdf=await PDFDocument.load(readFileSync(path));
  assert.equal(pdf.getAuthor(),reviewer);
  assert.equal(pdf.getPageCount(),4,'Expected two drawings and two note pages');
  const pages=pdf.getPages();
  const lookup=(obj,key)=>obj.lookup(PDFName.of(key));
  for(const [i,p] of pages.entries()){
    const mark=marks[Math.floor(i/2)];
    const links=p.node.Annots().asArray().map(ref=>pdf.context.lookup(ref));
    const link=links.find(item=>lookup(item,'Dest')?.get(0)?.toString()===pages[i^1].ref.toString());
    assert(link,'Missing internal link on page '+(i+1));
    if(i%2)continue;
    assert.equal(lookup(link,'Contents').decodeText(),mark.text,'Exported note text');
    const [x1,y1,x2,y2]=lookup(link,'Rect').asArray().map(n=>n.asNumber());
    const box=p.getCropBox();
    assert(Math.abs(((x1+x2)/2-box.x)/box.width-mark.x)<.012,'Incorrect pin X for '+mark.sheet);
    assert(Math.abs(1-((y1+y2)/2-box.y)/box.height-mark.y)<.012,'Incorrect pin Y for '+mark.sheet);
  }
}

async function exercise(browser,phone){
  const label=phone?'webkit-mobile':'chrome-desktop';
  const page=await browser.newPage({viewport:phone?{width:390,height:844}:{width:1366,height:850},
    hasTouch:phone,isMobile:phone,acceptDownloads:true});
  const errors=[];
  page.setDefaultTimeout(12000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',res=>{if(res.status()>=400&&!res.url().endsWith('favicon.ico'))errors.push(res.status()+' '+res.url());});
  page.on('dialog',async dialog=>{
    if(dialog.type()!=='confirm')errors.push('Unexpected '+dialog.type()+': '+dialog.message());
    await dialog.accept();
  });
  await page.route('**/*',route=>{
    if(['GET','HEAD'].includes(route.request().method()))return route.continue();
    errors.push('Unexpected write '+route.request().url());
    return route.abort();
  });
  const loc=s=>page.locator(s);
  const click=async s=>phone?loc(s).tap():loc(s).click();
  const shot=name=>page.screenshot({path:join(out,label+'-'+name+'.png')});
  const ready=async code=>{
    await page.waitForFunction(c=>{
      const img=document.querySelector('#drawingImage');
      return document.querySelector('#sheetPicker')?.value===c&&img?.complete&&img.naturalWidth>0&&
        img.getBoundingClientRect().width>0&&document.querySelector('#rawSheet')?.href.includes(c+'.pdf');
    },code);
    await loc('#paperState').waitFor({state:'hidden'});
    await loc('#paperView').scrollIntoViewIfNeeded();
  };
  const waitNotes=async n=>{
    await page.waitForFunction(count=>document.querySelectorAll('#comments .comment').length===count,n);
    await loc('#noteForm').waitFor({state:'hidden'});
  };
  const put=async(sheet,x,y,text)=>{
    await ready(sheet);
    const box=await loc('#drawingImage').boundingBox();
    const px=box.x+x*box.width,py=box.y+y*box.height;
    const viewport=await loc('#paperView').boundingBox();
    assert(px>viewport.x&&px<viewport.x+viewport.width&&py>viewport.y&&py<viewport.y+viewport.height,'Pin outside sheet viewport');
    if(phone)await page.touchscreen.tap(px,py);else await page.mouse.click(px,py);
    await loc('#remark').waitFor();
    assert(await loc('#savePin').isDisabled(),'Blank note should be disabled');
    await loc('#remark').fill(text);
    await click('#savePin');
    await loc('#comments .comment').filter({hasText:text}).waitFor();
    return {sheet,x,y,text};
  };
  try{
    const res=await page.goto(origin.href+'#downloads');
    assert.equal(res.status(),200);
    await loc('#library[open] #fileList').waitFor();
    assert.equal(await loc('#filesView').getAttribute('aria-pressed'),'true');
    await shot('downloads');
    if(!phone){
      await verifyDownloads(page);
      const [download]=await Promise.all([page.waitForEvent('download'),click('#sheetList a[download][href*="A-101.pdf"]')]);
      assert(readFileSync(await download.path()).equals(readFileSync(join(files,'A-101.pdf'))),'Browser download mismatch');
    }
    await click('#libraryClose');
    await loc('#library').waitFor({state:'hidden'});
    await click('#downloads');
    await loc('#library[open] #fileList').waitFor();
    await page.goto(origin.href+'#review/A-101');
    await page.reload();
    await loc('#library[open] #review').waitFor();
    await ready('A-101');
    assert.deepEqual((await loc('#sheetPicker option').evaluateAll(list=>list.map(o=>o.value))).sort(),sheets);
    assert(await loc('#pdfNotes').isDisabled(),'Empty review should not export');
    const originalWidth=(await loc('#drawingImage').boundingBox()).width;
    await click('#sheetIn');
    await page.waitForFunction(w=>document.querySelector('#drawingImage').getBoundingClientRect().width>w+2,originalWidth);
    // A pin placed on a zoomed sheet must stay registered after fitting the page.
    const a=await put('A-101',.34,.41,first);
    await waitNotes(1);
    await click('#sheetFit');
    await page.waitForFunction(w=>Math.abs(document.querySelector('#drawingImage').getBoundingClientRect().width-w)<2,originalWidth);
    const fitted=await loc('#drawingImage').boundingBox(),pin=await loc('#markers .pin').boundingBox();
    assert(Math.abs((pin.x+pin.width/2-fitted.x)/fitted.width-a.x)<.012,'Pin X changed on fit');
    assert(Math.abs((pin.y+pin.height/2-fitted.y)/fitted.height-a.y)<.012,'Pin Y changed on fit');
    await loc('#sheetPicker').selectOption('A-102');
    const b=await put('A-102',.64,.57,second);
    await waitNotes(2);
    await page.reload();
    await waitNotes(2);
    assert((await loc('#comments').textContent()).includes(second),'Missing second note after refresh');
    await loc('#comments .comment').filter({hasText:first}).click();
    await ready('A-101');
    await loc('#remark').waitFor();
    assert.equal(await loc('#remark').inputValue(),first);
    await loc('#remark').fill(revised);
    await click('#savePin');
    await waitNotes(2);
    await loc('#comments .comment').filter({hasText:revised}).waitFor();
    await loc('#author').fill(reviewer);
    await shot('review');
    const path=join(out,label+'-review.pdf');
    const [review]=await Promise.all([page.waitForEvent('download',{timeout:30000}),click('#pdfNotes')]);
    await review.saveAs(path);
    await verifyPDF(path,[{...a,text:revised},b]);
    await loc('#comments .comment').filter({hasText:second}).click();
    await click('#removePin');
    await waitNotes(1);
    assert((await loc('#comments').textContent()).includes(revised),'Wrong note deleted');
    await click('#clearReview');
    await waitNotes(0);
    await page.reload();
    await loc('#library[open] #noNotes').waitFor();
    assert(await loc('#pdfNotes').isDisabled(),'Cleared review persisted after reload');
    assert.equal(await loc('#author').inputValue(),'','Reviewer was not cleared');
    await page.goto(origin.href+'#review/A-101/0.25/0.50');
    await ready('A-101');
    await loc('#markers .spot').waitFor();
    await waitNotes(0);
    if(!phone){
      await loc('#paperView').press('Enter');
      await loc('#remark').pressSequentially('wasd');
      assert.equal(await loc('#remark').inputValue(),'wasd','Tour shortcuts swallowed review text');
      await click('#cancelPin');
      await waitNotes(0);
    }
    assert.deepEqual(errors,[]);
    console.log(label+': deep links, zoom, pin placement, persistence, edit, PDF links and coordinates, delete and clear passed.');
  }catch(err){
    if(errors.length)console.error(errors);
    console.error(label,await loc('#reviewStatus').allTextContents());
    await shot('failure').catch(()=>{});
    throw err;
  }finally{await page.close();}
}

const chrome=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']});
try{await exercise(chrome,false);}finally{await chrome.close();}
if(!args.includes('--skip-webkit')){
  const executable=webkit.executablePath();
  const cache=dirname(dirname(executable));
  const installed=existsSync(executable)?executable:existsSync(cache)&&readdirSync(cache)
    .filter(dir=>/^webkit-\d+$/.test(dir)).sort().reverse()
    .map(dir=>resolve(cache,dir,'pw_run.sh')).find(path=>existsSync(path));
  if(!installed)console.warn('WebKit is unavailable. Skipping the phone browser.');
  else{
    const browser=await webkit.launch({headless:true,executablePath:installed});
    try{await exercise(browser,true);}finally{await browser.close();}
  }
}
