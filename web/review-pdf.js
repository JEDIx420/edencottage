// Review files stay in this browser. Only pre-approved, unmarked project sheets are requested.
import { PDFDocument, PDFHexString, PDFName, PDFOperator, PageSizes, StandardFonts, rgb } from 'pdf-lib';

const sheetIDs = new Set(['A-101', 'A-102', 'A-103', 'S-01', 'A-201', 'A-202', 'A-301']);
const color = hex => rgb(...hex.match(/../g).map(pair => parseInt(pair, 16)/255));
const ink = color('1b332f'), rust = color('aa4a29'), white = color('ffffff');
const muted = color('536962'), rule = color('cdd5ce');
const [width, height] = PageSizes.A4;
const margin = 36, textLeft = 79, bodyWidth = width - margin - textLeft;
const textSize = 13, lineHeight = 20, notesTop = 161, notesEnd = height - 62;
const sans = 'Manrope, Arial, "Malayalam Sangam MN", "Noto Sans Malayalam", sans-serif';
const bodyFont = '500 13px ' + sans;

function number(page, bold, id, x, y) {
  const label = String(id), size = Math.min(13, 19 / bold.widthOfTextAtSize(label, 1));
  page.drawCircle({ x, y, size: 14.5, color: white });
  page.drawCircle({ x, y, size: 12.2, color: rust });
  page.drawText(label, {
    x: x - bold.widthOfTextAtSize(label, size)/2, y: y - size*.355,
    font: bold, size, color: white
  });
}

// Local GoTo links are optional conveniences. All pins and comments are also real page content.
function link(pdf, page, x, y, target, label) {
  const annotation = pdf.context.obj({
    Type: 'Annot', Subtype: 'Link', Border: [0, 0, 0], Rect: [x-15, y-15, x+15, y+15],
    Dest: [target.ref, 'Fit'], Contents: PDFHexString.fromText(label),
  });
  page.node.addAnnot(pdf.context.register(annotation));
}

function placePins(sheet, notes, bold) {
  const box = sheet.getCropBox();
  const points = notes.map(n => ({
    x: box.x + box.width*n.x, y: box.y + box.height*(1-n.y)
  }));
  const badges = [];
  const inside = p => p.x >= box.x+15 && p.x <= box.x+box.width-15 &&
                      p.y >= box.y+15 && p.y <= box.y+box.height-15;
  const close = (p, q) => Math.hypot(p.x-q.x, p.y-q.y) < 30;
  for (const point of points) {
    let marker = point;
    // At sheet edges and coincident pins, keep a dot at the exact location and offset only the number.
    if (!inside(point) || points.some(p => p !== point && close(p, point))) {
      search: for (let r=32; r<Math.hypot(box.width,box.height); r+=28) {
        const count = Math.ceil(2*Math.PI*r/22);
        for (let i=0; i<count; i++) {
          const angle = 2*Math.PI*i/count;
          const p = { x:point.x+Math.cos(angle)*r, y:point.y+Math.sin(angle)*r };
          if (inside(p) && !badges.some(q => close(q,p)) && !points.some(q => close(q,p))) {
            marker = p;
            break search;
          }
        }
      }
      sheet.drawLine({ start:point, end:marker, color:white, thickness:3 });
      sheet.drawLine({ start:point, end:marker, color:rust, thickness:1.3 });
      sheet.drawCircle({ ...point, size:4, color:rust, borderColor:white, borderWidth:1 });
    }
    badges.push(marker);
  }
  notes.forEach((n,i) => number(sheet, bold, n.id, badges[i].x, badges[i].y));
  return badges;
}

function wrap(text, measure, maxWidth) {
  const lines = [];
  const graphemes = typeof Intl.Segmenter === 'function' && new Intl.Segmenter(undefined, {granularity:'grapheme'});
  for (const paragraph of text.replace(/\r\n?/g,'\n').replace(/\t/g,'    ').split('\n')) {
    let line = '';
    for (const token of paragraph.match(/\s+|\S+/gu) || []) {
      if (line && measure(line + token) > maxWidth) {
        lines.push(line.trimEnd());
        line = '';
        if (!token.trim()) continue;
      }
      if (measure(token) <= maxWidth) { line += token; continue; }
      // Long URLs and scripts without spaces must still fit without splitting a joined character.
      const pieces = graphemes ? Array.from(graphemes.segment(token), g => g.segment) : Array.from(token);
      for (const piece of pieces) {
        if (line && measure(line + piece) > maxWidth) {
          lines.push(line);
          line = '';
        }
        line += piece;
      }
    }
    lines.push(line.trimEnd());
  }
  return lines;
}

// Browser shaping preserves Malayalam conjuncts, combining marks and emoji in the PDF.
// One small canvas at a time keeps the A3 drawing itself vector-sharp and limits phone memory.
async function image(pdf, w, h, paint) {
  const canvas = document.createElement('canvas');
  canvas.width = Math.ceil(w*3); canvas.height = Math.ceil(h*3);
  const ctx = canvas.getContext('2d', {alpha:false});
  if (!ctx) throw new Error('The browser could not create the review page.');
  ctx.scale(canvas.width/w, canvas.height/h);
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0,0,w,h);
  paint(ctx);
  const blob = await new Promise(resolve => canvas.toBlob(resolve,'image/png'));
  canvas.width = canvas.height = 1;
  if (!blob) throw new Error('The browser could not prepare the review text.');
  return pdf.embedPng(await blob.arrayBuffer());
}

// Associate the original characters with the shaped image for PDF text extraction.
function shapedText(pdf, page, font, bitmap, value, x, y, w, h) {
  page.drawImage(bitmap,{x,y,width:w,height:h});
  const properties = pdf.context.obj({ ActualText:PDFHexString.fromText(value) });
  page.pushOperators(PDFOperator.of('BDC',[PDFName.of('Span'),properties]));
  page.drawText(' ',{x,y:y+h*.34,size:12,font,opacity:0});
  page.pushOperators(PDFOperator.of('EMC'));
}

async function logHeader(pdf, sheet, title, reviewer, date) {
  const w = width-2*margin;
  return image(pdf,w,122,ctx => {
    ctx.fillStyle = '#1b332f';
    ctx.font = '600 24px Garamond, Georgia, serif';
    ctx.fillText('Eden Cottage',0,24);
    ctx.fillStyle = '#aa4a29';
    ctx.font = '800 10px '+sans;
    ctx.textAlign = 'right';
    ctx.fillText(__REVISION__+'   /   CONCEPT ONLY',w,22);
    ctx.fillRect(0,37,w,1.25);
    ctx.textAlign = 'left';
    ctx.fillText(sheet+'    /    REVIEW NOTES',0,57);
    ctx.fillStyle = '#1b332f';
    ctx.font = '600 34px Garamond, Georgia, serif';
    ctx.fillText(title,0,90,w);
    ctx.fillStyle = '#536962';
    ctx.font = '600 11.5px '+sans;
    ctx.textAlign = 'right';
    ctx.fillText(date,w,114);
    ctx.textAlign = 'left';
    ctx.fillText(reviewer,0,114,w-ctx.measureText(date).width-18);
  });
}

async function addLog(pdf, sheet, entries, pins, reviewer, date, font, bold) {
  const {sheet:id, title} = entries[0];
  const header = await logHeader(pdf,id,title,reviewer,date);
  const metrics = document.createElement('canvas').getContext('2d');
  metrics.font = bodyFont;
  let page, top, sequence = 0;
  const next = () => {
    page = pdf.addPage(PageSizes.A4);
    top = notesTop;
    shapedText(pdf,page,font,header,
      ['Eden Cottage',__REVISION__+' / Concept only',id+' / Review notes',title,reviewer,date].join('\n'),
      margin,height-140,width-2*margin,122);
    page.drawLine({start:{x:margin,y:48},end:{x:width-margin,y:48},color:rule,thickness:.8});
    page.drawText('Select a note number to return to the drawing.',{x:margin,y:28,size:10,color:muted,font});
    const ref = id+'    /    '+String(++sequence).padStart(2,'0');
    page.drawText(ref,{x:width-margin-bold.widthOfTextAtSize(ref,10),y:28,size:10,color:ink,font:bold});
  };
  for (let i=0; i<entries.length; i++) {
    const note = entries[i];
    let shaped = false;
    try { font.encodeText(note.text.replace(/[\r\n\t]/g,'')); }
    catch { shaped = true; }
    const measure = str => shaped ? metrics.measureText(str).width : font.widthOfTextAtSize(str,textSize);
    const lines = wrap(note.text,measure,bodyWidth-5);
    const overhead = 46;
    for (let first=0; first<lines.length;) {
      const remaining = lines.length - first;
      const needed = Math.min(overhead+remaining*lineHeight,notesEnd-notesTop);
      if (!page || top+needed>notesEnd) next();
      const part = lines.slice(first, first + Math.floor((notesEnd-top-overhead)/lineHeight));
      const badgeY = height-top-27, x = margin+14;
      if (first===0) link(pdf,sheet,pins[i].x,pins[i].y,page,note.text);
      link(pdf,page,x,badgeY,sheet,'Return to '+id+', pin '+note.id);
      number(page,bold,note.id,x,badgeY);
      const location = (100*note.x).toFixed(2)+'% from left     /     '+(100*note.y).toFixed(2)+'% from top';
      page.drawText(location+(first?'     /     Continued':''),{x:textLeft,y:height-top-20,size:10,color:muted,font});
      if (shaped) {
        const h = part.length*lineHeight + 6;
        const bitmap = await image(pdf,bodyWidth+3,h,ctx => {
          ctx.font = bodyFont;
          ctx.fillStyle = '#1b332f';
          part.forEach((s,k) => ctx.fillText(s,2,16+k*lineHeight,bodyWidth-2));
        });
        shapedText(pdf,page,font,bitmap,part.join('\n'),textLeft-2,height-top-26-h,bodyWidth+3,h);
      } else {
        part.forEach((s,k) => page.drawText(s,{
          x:textLeft,y:height-top-42-k*lineHeight,size:textSize,font,color:ink
        }));
      }
      top += overhead + part.length*lineHeight;
      page.drawLine({start:{x:margin,y:height-top},end:{x:width-margin,y:height-top},color:rule,thickness:.6});
      first += part.length;
    }
  }
}

export async function makeReviewPDF({notes, author, base}) {
  if (!Array.isArray(notes) || !notes.length) throw new Error('Add a note before exporting a review.');
  const groups = new Map();
  notes.forEach((n,i) => {
    if (!sheetIDs.has(n.sheet) || ![n.x,n.y].every(v => Number.isFinite(v) && v>=0 && v<=1)) {
      throw new Error('Check the drawing and location for note '+(i+1)+'.');
    }
    if (!groups.has(n.sheet)) groups.set(n.sheet,[]);
    groups.get(n.sheet).push({...n,id:i+1});
  });
  const pdf = await PDFDocument.create();
  const now = new Date();
  const date = new Intl.DateTimeFormat('en-GB',{day:'numeric',month:'long',year:'numeric'}).format(now);
  const name = author?.trim();
  const reviewer = name ? 'Reviewed by '+name : 'Family review';
  pdf.setTitle('Eden Cottage | Review notes | '+__REVISION__);
  pdf.setAuthor(name || 'Eden Cottage');
  pdf.setCreator('Eden Cottage');
  pdf.setSubject('Concept only');
  pdf.setCreationDate(now);
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const bold = await pdf.embedFont(StandardFonts.HelveticaBold);
  if (document.fonts) await Promise.allSettled([
    document.fonts.load('600 34px Garamond'), document.fonts.load('500 13px Manrope'),
    document.fonts.load('800 10px Manrope')
  ]);
  for (const [id,entries] of groups) {
    const response = await fetch(new URL(id+'.pdf?v='+__REVISION__+'-services',base), {credentials:'omit',referrerPolicy:'no-referrer'});
    if (!response.ok) throw new Error('Could not load '+id+'. Check your connection and try again.');
    const source = await PDFDocument.load(await response.arrayBuffer());
    if (source.getPageCount()!==1 || source.getPage(0).getRotation().angle!==0) {
      throw new Error('Unexpected drawing format for '+id+'.');
    }
    const [sheet] = await pdf.copyPages(source,[0]);
    pdf.addPage(sheet);
    const pins = placePins(sheet,entries,bold);
    await addLog(pdf,sheet,entries,pins,reviewer,date,font,bold);
  }
  return new Blob([await pdf.save()],{type:'application/pdf'});
}
