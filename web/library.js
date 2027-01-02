import {feedback} from './feedback.js';
import {sheetViewport} from './sheet.js';

const sheets = new Map([
  ['A-101','Ground floor'], ['A-102','First floor'], ['A-103','Roof terrace'],
  ['S-01','Site and approach'], ['A-201','North and east elevations'],
  ['A-202','South and west elevations'], ['A-301','Stair and roof section']
]);
const sets = [
  ['Coordination-'+__REVISION__+'.pdf','Services & site checks','Utility diagrams and septic option · PDF'],
  ['Plans.pdf','Floor plans only','Ground, first and roof · A3 at 1:75'],
  ['Plans-JPEG-'+__REVISION__+'.zip','Floor plans as JPEGs','Three full sheets · 240 dpi'],
  ['Engineering-'+__REVISION__+'.zip','Engineering pack','PDFs, DXFs, IFC, CSV schedules and scale guide']
];
const editable = [
  ['Plans.dxf','Floor plans','Three levels · 1:1 in millimetres'],
  ['Site-and-elevations.dxf','Site, elevations and section','Four elevations · 1:1 in millimetres'],
  ['Services-'+__REVISION__+'.dxf','3D service routes','Separate layers · Concept only · millimetres'],
  ['Eden-Cottage.ifc','Building model','IFC4 · House and carport'],
  ['Eden-Cottage.glb','Furnished 3D model','GLB · Desktop and Android'],
  ['Eden-Cottage.usdz','Apple Quick Look','USDZ · iPhone, iPad and Mac']
];
const sizes = __FILE_SIZES__;
function size(file) {
  const bytes = sizes[file];
  return bytes >= 1e6 ? (bytes/1e6).toFixed(1)+' MB' : Math.ceil(bytes/1000)+' KB';
}
const published = 'https://jedix420.github.io/edencottage/';
const offline = location.protocol === 'file:';
const base = new URL('current/', offline ? published : location.href).href;
const storeKey = 'eden-cottage-'+__REVISION__.toLowerCase()+'-review';
const $ = id => document.getElementById(id);
const validCoord = v => Number.isFinite(v) && v>=0 && v<=1;

export function library({svg,suspend}) {
  const modal = $('library'), picker = $('sheetPicker'), remark = $('remark'), author = $('author');
  const art = sheetViewport(place);
  let code = 'A-101', notes = [], editing = null, spot = null;
  let file = null, revision = 0, exporting = false;
  const icon = key => '<i aria-hidden="true">'+svg(key)+'</i>';
  // Only the fixed catalogue is HTML. All user-written content goes into text nodes.
  function populate(list, items) {
    $(list).innerHTML = items.map(([name,title,info])=>
      '<a class="downloadItem" data-file="'+name+'"><span class="kind">'+name.split('.').pop().toUpperCase()+
      '</span><span class="fileTitle">'+title+'<small>'+info+'</small></span><span class="fileSize">'+size(name)+
      '</span>'+icon('download')+'</a>').join('');
  }
  populate('setsList',sets);
  populate('editList',editable);
  for (const [id,title] of sheets) {
    picker.add(new Option(id+' · '+title,id));
    const row = document.createElement('div');
    row.className = 'sheetRow';
    row.innerHTML = '<button class="sheetTitle" title="Review '+id+'"><span class="code">'+id+'</span>'+title+
      icon('pen')+'</button>'+['pdf','jpg'].map(ext=>{
        const name = id+'.'+ext, type = ext==='jpg' ? 'JPEG' : 'PDF';
        return '<a class="format" aria-label="Download '+id+' '+title+' '+type+'" title="'+title+' · '+size(name)+
          '" data-file="'+name+'">'+icon('download')+type+'</a>';
      }).join('');
    row.querySelector('button').onclick = () => show(id);
    $('sheetList').append(row);
  }
  for(const link of document.querySelectorAll('[data-page]')){
    link.href=new URL(link.dataset.page,offline?published:location.href).href;
    if(offline){link.target='_blank';link.rel='noopener';}
  }
  for(const link of document.querySelectorAll('[data-study]')){
    link.href=new URL(link.dataset.study,base).href;
    if (offline) {link.target='_blank';link.rel='noopener';}
  }
  for (const a of modal.querySelectorAll('[data-file]')) {
    const name = a.dataset.file;
    a.href = base+name+'?v='+__REVISION__+'-services';
    if ('open' in a.dataset || offline) {
      a.target = '_blank';
      a.rel = 'noopener';
    }
    if (!('open' in a.dataset)) a.download = name;
  }
  for (const el of modal.querySelectorAll('[data-mb]')) el.textContent = size(el.dataset.mb);
  if (offline) {
    const note = document.createElement('p');
    note.innerHTML = 'Downloads and review need internet access. <a href="'+published+'#downloads" target="_blank" rel="noopener">Open the online library ↗</a>';
    $('fileList').prepend(note);
  }
  function status(message = '') {
    $('reviewStatus').hidden = !message;
    $('reviewStatus').textContent = message;
  }
  function storageFailure() {
    $('privacy').textContent = 'Browser storage unavailable. Send your PDF or copy your notes before closing this page.';
  }
  try {
    const record = JSON.parse(localStorage.getItem(storeKey)||'{}');
    if (Array.isArray(record.notes)) {
      notes = record.notes.filter(n=>n && sheets.has(n.sheet) && validCoord(n.x) && validCoord(n.y) &&
        typeof n.text==='string' && n.text.length<=420).map(n=>({...n,title:sheets.get(n.sheet)}));
    }
    if (typeof record.author==='string') author.value = record.author.slice(0,60);
  } catch { storageFailure(); }
  function persist() {
    revision++;
    file = null;
    $('sendNotes').hidden = true;
    status();
    try { localStorage.setItem(storeKey,JSON.stringify({notes,author:author.value})); }
    catch { storageFailure(); }
  }
  function hash(value) {
    if (location.hash===value) return;
    try { history.replaceState(null,'',location.pathname+location.search+value); } catch {}
  }
  function discard() {
    if (!editing) return true;
    const original = notes[editing.index];
    const dirty = original ? original.text!==remark.value || original.x!==editing.x || original.y!==editing.y
                           : !!remark.value.trim();
    if (dirty && !confirm('Discard the unsaved changes to this note?')) return false;
    editing = null;
    draw();
    return true;
  }
  const inbox = feedback({getNotes:()=>notes,reviewText,openSheet:()=>show(code)});
  function show(sheet, target = null) {
    if (!discard()) { picker.value = code; return; }
    const reviewing = sheets.has(sheet), sending = sheet==='feedback';
    if (!modal.open) {
      const level = suspend();
      if (level>=0 && level<=2) code = [...sheets.keys()][level];
      modal.showModal();
    }
    modal.classList.toggle('reviewing',reviewing);
    $('fileList').hidden = reviewing || sending;
    $('feedbackPanel').hidden = !sending;
    modal.classList.toggle('sending',sending);
    $('feedbackView').setAttribute('aria-pressed',String(sending));
    $('review').hidden = !reviewing;
    $('filesView').setAttribute('aria-pressed',String(!reviewing && !sending));
    $('markView').setAttribute('aria-pressed',String(reviewing));
    if (sending) {
      hash('#feedback');
      inbox.show();
      return;
    }
    if (!reviewing) {
      hash('#downloads');
      if (!$('coverThumb').src) $('coverThumb').src = base+'cover.jpg?v='+__REVISION__;
      return;
    }
    code = sheet;
    picker.value = code;
    spot = target;
    hash('#review/'+code+(target ? '/'+target.x+'/'+target.y : ''));
    $('rawSheet').href = base+code+'.pdf?v='+__REVISION__+'-services';
    $('review').scrollTop = 0;
    status(spot ? 'The highlighted ring marks the location in a shared note.' : '');
    art.load(base+code+'.jpg?v='+__REVISION__+'-services',code+' · '+sheets.get(code));
    draw();
  }
  function close() {
    if (!discard()) return;
    modal.close();
    hash('');
  }
  function route() {
    const [page,id,x,y] = location.hash.slice(1).split('/');
    if (page==='downloads') show();
    else if (page==='feedback') show('feedback');
    else if (page==='review') show(sheets.has(id) ? id : 'A-101',
      x && y && validCoord(+x) && validCoord(+y) ? {x:+x,y:+y} : null);
    else if (modal.open) close();
  }
  $('downloads').onclick = $('fallbackFiles').onclick = $('filesView').onclick = () => show();
  $('feedbackView').onclick = $('feedback').onclick = $('toFeedback').onclick = () => show('feedback');
  $('markView').onclick = () => { if ($('review').hidden) show(code); };
  picker.onchange = () => show(picker.value);
  $('libraryClose').onclick = close;
  modal.oncancel = e => { e.preventDefault(); if (editing) discard(); else close(); };
  addEventListener('hashchange',route);

  function markers() {
    const layer = $('markers');
    layer.replaceChildren();
    function mark(pt,index) {
      const shared = index===undefined;
      const node = document.createElement(shared ? 'span' : 'button');
      node.style.left = pt.x*100+'%';
      node.style.top = pt.y*100+'%';
      if (shared) node.className = 'spot';
      else {
        node.className = 'pin'+(editing?.index===index ? ' chosen' : '');
        node.textContent = index+1;
        node.setAttribute('aria-label','Edit note '+(index+1));
        node.onclick = () => edit(index);
      }
      layer.append(node);
    }
    if (spot) mark(spot);
    notes.forEach((note,i)=>{ if (note.sheet===code && editing?.index!==i) mark(note,i); });
    if (editing) mark(editing,editing.index);
  }
  function draw() {
    const count = notes.length;
    $('noteCount').hidden = !count;
    $('noteCount').textContent = count;
    $('commentTotal').textContent = count+' note'+(count===1?'':'s');
    $('noNotes').hidden = !!count;
    $('noteForm').hidden = !editing;
    $('reviewBook').hidden = !!editing;
    $('removePin').hidden = !editing || editing.index===count;
    $('pdfNotes').disabled = !count || exporting;
    $('copyNotes').disabled = !count;
    $('clearReview').hidden = !count && !author.value;
    if (editing) {
      $('editingPin').textContent = 'Pin '+(editing.index+1)+' · '+code;
      $('savePin').disabled = !remark.value.trim();
    }
    $('comments').replaceChildren();
    notes.forEach((n,i)=>{
      const item = document.createElement('button');
      item.className = 'comment';
      item.innerHTML = '<span class="num">'+(i+1)+'</span><span class="summary"><b>'+n.sheet+' · '+n.title+
        '</b><small></small></span>'+icon('pen');
      item.querySelector('small').textContent = n.text;
      item.onclick = () => edit(i);
      $('comments').append(item);
    });
    markers();
  }
  function focus() {
    $('review').scrollTop = 0;
    modal.querySelector('.reviewRail').scrollTop = 0;
    remark.focus({preventScroll:true});
    $('noteForm').scrollIntoView({block:'nearest'});
  }
  function edit(index) {
    if (editing?.index===index) { focus(); return; }
    if (!discard()) return;
    const note = notes[index];
    show(note.sheet);
    art.fit();
    editing = {index,x:note.x,y:note.y};
    remark.value = note.text;
    draw();
    focus();
  }
  function place({x,y}) {
    if (!editing) {
      remark.value = '';
      editing = {index:notes.length};
    }
    Object.assign(editing,{x,y});
    status();
    draw();
    focus();
  }
  function finish() {
    editing = null;
    remark.value = '';
    persist();
    draw();
    $('review').scrollTop = 0;
  }
  author.oninput = () => { persist(); $('clearReview').hidden = !notes.length && !author.value; };
  remark.oninput = () => { $('savePin').disabled = !remark.value.trim(); };
  remark.onkeydown = e => {
    if ((e.metaKey || e.ctrlKey) && e.key==='Enter') { e.preventDefault(); $('savePin').click(); }
  };
  $('noteForm').onsubmit = e => {
    e.preventDefault();
    if (!editing || !remark.value.trim()) return;
    const {index,x,y} = editing;
    notes[index] = {x,y,sheet:code,title:sheets.get(code),text:remark.value.trim()};
    finish();
    $('comments').children[index].scrollIntoView({block:'nearest'});
  };
  $('cancelPin').onclick = discard;
  $('removePin').onclick = () => {
    if (!confirm('Delete this note and renumber the remaining pins?')) return;
    notes.splice(editing.index,1);
    finish();
  };
  $('clearReview').onclick = () => {
    if (!confirm('Clear all review notes and the reviewer name from this browser?')) return;
    inbox.clear();
    notes = [];
    author.value = '';
    finish();
  };
  function reviewText() {
    const name = author.value.trim();
    return ['Eden Cottage · Concept '+__REVISION__+(name ? ' · '+name : ''),...notes.map((n,i)=>
      (i+1)+'. '+n.sheet+' · '+n.title+'\n'+n.text+'\n'+published+'#review/'+n.sheet+'/'+n.x.toFixed(6)+'/'+n.y.toFixed(6)
    )].join('\n\n');
  }
  $('copyNotes').onclick = async () => {
    const text = reviewText();
    try { await navigator.clipboard.writeText(text); }
    catch {
      const input = document.createElement('textarea');
      input.value = text;
      input.readOnly = true;
      status('Select and copy the notes below.');
      $('reviewStatus').append(input);
      input.select();
      try { if (!document.execCommand('copy')) return; } catch { return; }
    }
    status('Copied with links to the marked spots. Paste into a message to the owner.');
  };
  $('pdfNotes').onclick = async () => {
    if (!notes.length || exporting) return;
    const stamp = revision, button = $('pdfNotes'), title = button.querySelector('span');
    exporting = true;
    button.disabled = true;
    title.textContent = 'Preparing…';
    status();
    try {
      if (!file) {
        const snapshot = {notes:[...notes],author:author.value,base};
        const {makeReviewPDF} = await import(new URL('review-pdf.js?v='+__REVISION__,base).href);
        const blob = await makeReviewPDF(snapshot);
        if (stamp!==revision) { status('Your notes changed. Download again for the latest review.'); return; }
        file = new File([blob],'Eden-Cottage-'+__REVISION__+'-Review.pdf',{type:'application/pdf'});
      }
      const link = document.createElement('a');
      link.href = URL.createObjectURL(file);
      link.download = file.name;
      modal.append(link);
      link.click();
      link.remove();
      setTimeout(()=>URL.revokeObjectURL(link.href),60000);
      $('sendNotes').hidden = !navigator.canShare?.({files:[file]});
      status('Marked PDF ready. Send it to the owner to share your review.');
    } catch (e) {
      status('Could not prepare the PDF. Check your connection or use Copy notes to return your review.');
    } finally {
      exporting = false;
      button.disabled = !notes.length;
      title.textContent = 'Marked PDF';
      if (modal.open && !$('review').hidden) $('reviewStatus').scrollIntoView({block:'nearest'});
    }
  };
  $('sendNotes').onclick = async () => {
    if (!file) return;
    try { await navigator.share({files:[file],title:'Eden Cottage · '+__REVISION__+' review'}); }
    catch (e) { if (e.name!=='AbortError') status('Attach the downloaded PDF to a message to the owner.'); }
  };
  draw();
  route();
}
