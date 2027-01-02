// Render the same review to A4 and exercise the energy calculations offline.
import {chromium} from 'playwright';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const {revision}=JSON.parse(readFileSync(new URL('../vincy/accepted/scene.json',import.meta.url)));
const path=new URL('../docs/current/',import.meta.url);
const browser=await chromium.launch({channel:'chrome'});
try {
  const page=await browser.newPage({viewport:{width:1200,height:830}});
  await page.goto(new URL('index.html',path).href);
  await page.evaluate(async()=>Promise.all([...document.images].map(im=>{im.loading='eager';return im.decode();})));
  const val=id=>page.locator('#'+id).textContent();
  assert.equal(await val('size'),'4.71 kWp');
  assert.equal(await val('produce'),'20.0 kWh');
  await page.fill('#hours','8');
  assert.equal(await val('use'),'28.8 kWh');
  await page.fill('#yield','3');
  assert.equal(await val('produce'),'15.0 kWh');
  await page.fill('#yield','0');
  assert.equal(await val('size'),'—');
  await page.click('button[type=reset]');
  await page.waitForFunction(()=>document.querySelector('#size').value==='4.71 kWp');
  await page.evaluate(()=>document.querySelectorAll('a[href^="../"]').forEach(a=>a.href='https://jedix420.github.io/edencottage/'+a.getAttribute('href').slice(3)));
  await page.evaluate(()=>document.querySelectorAll('a[href="checks.html"]').forEach(a=>a.href='https://jedix420.github.io/edencottage/current/checks.html'));
  await page.pdf({path:fileURLToPath(new URL('Design-review-'+revision+'.pdf',path)),printBackground:true,preferCSSPageSize:true,
    displayHeaderFooter:true,headerTemplate:'<span></span>',
    footerTemplate:'<div style="margin:0 17mm;width:100%;font:9px Arial;color:#38564a;border-top:1px solid #becac1;padding-top:7px;display:flex;justify-content:space-between"><span>EDEN COTTAGE　 /　 '+revision+'　　 CONCEPT ONLY</span><span><span class="pageNumber"></span>　/　<span class="totalPages"></span></span></div>'});
  for(const width of [320,390,760,1100]){
    await page.setViewportSize({width,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Study page overflow at '+width);
  }
  console.log('Solar calculator and mobile layouts passed. A4 review created.');
}finally{await browser.close();}
