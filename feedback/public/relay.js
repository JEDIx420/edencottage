// A write-only bridge to Netlify Forms. Only exchange messages with the parent viewer.
const viewer = 'https://jedix420.github.io';
let used = false;
window.addEventListener('message', async e => {
  if (used || e.origin!==viewer || e.source!==parent || parent===window) return;
  const data = e.data;
  if (!data || data.type!=='eden-submit' || !/^EC-[A-F0-9]{12}$/.test(data.reference)) return;
  used = true;
  let ok = false;
  try {
    const params = new URLSearchParams(new FormData(document.forms['design-review']));
    for (const [key,max] of Object.entries({reviewer:60,suggestion:2000,sheets:100,notes:100000,revision:12,reference:15,website:180})) {
      if (typeof data[key]!=='string' || data[key].length>max) throw Error('Invalid field');
      params.set(key,data[key]);
    }
    if (data.website || (!data.suggestion.trim() && !data.notes.trim())) throw Error('Invalid review');
    const response = await fetch('/received', {method:'POST',body:params,credentials:'omit',redirect:'follow'});
    ok = response.ok && (await response.text()).includes('review-accepted');
  } catch { /* No confirmation. Keep the original draft available in the viewer. */ }
  parent.postMessage({type:'eden-receipt',ok,reference:data.reference},viewer);
});
if (window!==parent) parent.postMessage({type:'eden-ready'},viewer);
