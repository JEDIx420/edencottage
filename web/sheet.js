// Keep pin locations as fractions of the whole sheet, independent of pan, zoom or DPI.
export function sheetViewport(onPin) {
  const $ = id => document.getElementById(id);
  const view = $('paperView'), paper = $('paper'), img = $('drawingImage'), state = $('paperState');
  const clamp = (v, min, max) => Math.max(min, Math.min(max, v));
  const pointers = new Map();
  let ratio, width, height, left, top, multiplier, active, dragged, start;
  function layout(cx = .5, cy = .5, px = view.clientWidth/2, py = view.clientHeight/2) {
    if (!view.clientWidth || !view.clientHeight || paper.hidden) return;
    const vw = view.clientWidth, vh = view.clientHeight;
    width = Math.min(vw-22, (vh-14)*ratio)*multiplier;
    height = width/ratio;
    const offset = (pos, frame, size) => size <= frame ? (frame-size)/2 : clamp(pos, frame-size-8, 8);
    left = offset(px - cx*width, vw, width);
    top = offset(py - cy*height, vh, height);
    Object.assign(paper.style, {
      width: width+'px', height: height+'px', transform: 'translate3d('+left+'px,'+top+'px,0)'
    });
    $('sheetIn').disabled = multiplier >= 16;
    $('sheetOut').disabled = multiplier <= 1;
  }
  function fit() { multiplier = 1; layout(); }
  function panZoom(factor, x = view.clientWidth/2, y = view.clientHeight/2, dx = 0, dy = 0) {
    if (paper.hidden) return;
    multiplier = clamp(multiplier*factor, 1, 16);
    layout((x-left)/width, (y-top)/height, x+dx, y+dy);
  }
  function pin(x, y) {
    if (paper.hidden) return;
    const px = (x-left)/width, py = (y-top)/height;
    if (px>=0 && px<=1 && py>=0 && py<=1) onPin({x:px, y:py});
  }
  function load(url, name) {
    if (url === active && (state.hidden || !paper.hidden)) return;
    pointers.clear();
    active = url;
    img.alt = name;
    state.textContent = 'Loading sheet…';
    state.hidden = false;
    paper.hidden = true;
    img.onload = () => {
      if (!img.naturalWidth) return;
      ratio = img.naturalWidth/img.naturalHeight;
      state.hidden = true;
      paper.hidden = false;
      fit();
    };
    img.onerror = () => {
      active = null;
      state.textContent = 'The drawing could not load. Check your connection, then reopen the sheet or use Open PDF.';
    };
    img.src = url;
  }
  new ResizeObserver(fit).observe(view);
  $('sheetIn').onclick = () => panZoom(1.5);
  $('sheetOut').onclick = () => panZoom(1/1.5);
  $('sheetFit').onclick = fit;
  view.addEventListener('wheel', e => {
    e.preventDefault();
    const {x, y} = point(e);
    panZoom(Math.exp(clamp(-e.deltaY*(e.ctrlKey ? .012 : .002), -.55, .55)), x, y);
  }, {passive:false});
  function point(e) {
    const r = view.getBoundingClientRect();
    return {x:e.clientX-r.left, y:e.clientY-r.top};
  }
  function gesture() {
    const [p,q] = pointers.values();
    return q ? {x:(p.x+q.x)/2, y:(p.y+q.y)/2, distance:Math.max(1,Math.hypot(p.x-q.x,p.y-q.y))}
             : {...p, distance:1};
  }
  view.onpointerdown = e => {
    if (pointers.size>=2 || e.button !== 0 || e.target.closest('.pin') || paper.hidden) return;
    view.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,point(e));
    dragged = pointers.size>1;
    start = point(e);
  };
  view.onpointermove = e => {
    if (!pointers.has(e.pointerId)) return;
    const p = point(e);
    if (!dragged && Math.hypot(p.x-start.x,p.y-start.y)<5) return;
    dragged = true;
    view.classList.add('panning');
    const prev = gesture();
    pointers.set(e.pointerId,p);
    const next = gesture();
    if(pointers.size===2&&(Math.min(prev.distance,next.distance)<26||
      Math.max(prev.distance/next.distance,next.distance/prev.distance)>1.7))return;
    panZoom(next.distance/prev.distance, prev.x, prev.y, next.x-prev.x, next.y-prev.y);
  };
  view.onlostpointercapture = view.onpointercancel = view.onpointerup = e => {
    if (!pointers.delete(e.pointerId)) return;
    if (!pointers.size) view.classList.remove('panning');
    if (e.type==='pointerup' && !dragged) {
      const {x,y} = point(e);
      pin(x,y);
    }
  };
  view.onkeydown = e => {
    if (e.target!==view || e.ctrlKey || e.metaKey || e.altKey) return;
    const moves = {ArrowUp:[0,60], ArrowDown:[0,-60], ArrowLeft:[60,0], ArrowRight:[-60,0]};
    if (moves[e.key]) panZoom(1,undefined,undefined,...moves[e.key]);
    else if (['+','='].includes(e.key)) panZoom(1.5);
    else if (e.key==='-') panZoom(1/1.5);
    else if (e.key==='Enter') pin(view.clientWidth/2, view.clientHeight/2);
    else return;
    e.preventDefault();
  };
  return {load,fit};
}
