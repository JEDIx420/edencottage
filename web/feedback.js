// Netlify serves a static form and accepts the write on its own origin.
// No read API, dashboard token, comment text or reviewer data belongs in a URL.
const inbox = 'https://eden-cottage-inbox.netlify.app';
const viewer = 'https://jedix420.github.io';
const $ = id => document.getElementById(id);

function send(data) {
  return new Promise((resolve,reject)=>{
    const frame = document.createElement('iframe');
    frame.hidden = true;
    frame.title = 'Private feedback submission';
    frame.referrerPolicy = 'no-referrer';
    frame.src = inbox+'/__forms.html';
    let started = false;
    const timeout = setTimeout(()=>finish(false),25000);
    function finish(ok) {
      clearTimeout(timeout);
      window.removeEventListener('message',receive);
      frame.remove();
      if (ok) resolve();
      else reject(new Error('No confirmation'));
    }
    function receive(e) {
      if (e.origin!==inbox || e.source!==frame.contentWindow) return;
      if (e.data?.type==='eden-ready' && !started) {
        started = true;
        frame.contentWindow.postMessage({...data,type:'eden-submit'},inbox);
      } else if (started && e.data?.type==='eden-receipt' && e.data.reference===data.reference) {
        finish(e.data.ok===true);
      }
    }
    frame.onerror = () => finish(false);
    window.addEventListener('message',receive);
    document.body.append(frame);
  });
}

export function feedback({getNotes,reviewText,openSheet}) {
  const form = $('suggestionForm'), message = $('suggestion'), reviewer = $('reviewer');
  const include = $('includePins'), button = $('submitReview'), response = $('submissionState');
  const allowed = location.origin===viewer;
  $('onlineOnly').hidden = allowed;
  let pending = false, sent = false, previous, reference;
  function update() {
    const notes = getNotes();
    const count = include.checked ? notes.length : 0;
    $('includeRow').hidden = !notes.length;
    $('pinSummary').hidden = !count;
    $('includeCount').textContent = 'Include '+notes.length+' saved note'+(notes.length===1?'':'s');
    $('feedbackPrompt').textContent = count ? 'Additional comments (optional)' : 'What would you change?';
    button.disabled = !allowed || pending || sent || (!count && !message.value.trim());
    button.textContent = pending ? 'Submitting…' : sent ? 'Submitted' : 'Submit feedback';
    $('submitAnother').hidden = !sent;
    for (const field of [message,include,reviewer]) field.disabled = pending || sent;
    $('pinEditor').disabled = pending;
  }
  function show() {
    if (pending) return;
    const notes = getNotes();
    const summary = $('pinSummary');
    summary.replaceChildren();
    for (const [i,n] of notes.entries()) {
      const line = document.createElement('p');
      line.textContent = (i+1)+'. '+n.sheet+' · '+n.text;
      summary.append(line);
    }
    if (sent && previous!==snapshot()) reset();
    if (!sent) reviewer.value = $('author').value;
    $('pinEditor').textContent = notes.length ? 'Review pins' : 'Pin a spot on a drawing';
    update();
  }
  function snapshot() {
    return JSON.stringify([reviewer.value.trim(),message.value.trim(),include.checked ? reviewText() : '']);
  }
  function reset() {
    sent = false;
    response.hidden = true;
    message.value = '';
    include.checked = false;
    update();
  }
  $('submitAnother').onclick = () => { reset(); message.focus(); };
  $('pinEditor').onclick = () => { if (!sent) include.checked = true; openSheet(); };
  reviewer.oninput = () => {
    $('author').value = reviewer.value;
    $('author').dispatchEvent(new Event('input'));
  };
  message.oninput = include.onchange = update;
  function notify(str,success) {
    response.textContent = str;
    response.classList.toggle('failure',!success);
    response.hidden = false;
    response.scrollIntoView({block:'nearest'});
  }
  form.onsubmit = async e => {
    e.preventDefault();
    update();
    if (button.disabled || $('website').value) return;
    const notes = include.checked ? getNotes() : [];
    const text = notes.length ? reviewText() : '';
    if (text.length>100000) {
      notify('This review is too long. Submit a smaller group of notes or use the marked PDF.',false);
      return;
    }
    const key = snapshot();
    if (previous!==key) {
      previous = key;
      reference = 'EC-'+Array.from(crypto.getRandomValues(new Uint8Array(6)),n=>n.toString(16).padStart(2,'0')).join('').toUpperCase();
    }
    pending = true;
    response.hidden = true;
    update();
    try {
      await send({reviewer:reviewer.value.trim()||'Anonymous',suggestion:message.value.trim(),notes:text,
        sheets:[...new Set(notes.map(n=>n.sheet))].join(', '),revision:__REVISION__,reference,website:''});
      sent = true;
      notify('Feedback submitted. Thank you! Your reference is '+reference+'.',true);
    } catch {
      notify('Delivery could not be confirmed. Your text is still here. Check your connection and retry. Reference '+reference+'.',false);
    } finally {
      pending = false;
      update();
    }
  };
  return {show,clear(){if (!pending) {reset();reviewer.value='';include.checked=true;previous=null;}}};
}
