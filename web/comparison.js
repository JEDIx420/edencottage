// Orbit shares a camera. A named walk pairs the two room presets even if a room moved.
const $=id=>document.getElementById(id);

export function comparison({changes,approved,revision,distinct,suspend,goTo,destination,redraw,select}){
  const tools=$('compareTools'),split=$('split'),list=$('revisions');
  const views=[...tools.querySelectorAll('[data-version]')];
  let mode='split';

  function update(){
    const percent=split.valueAsNumber;
    $('divider').style.setProperty('--cut',percent+'%');
    split.setAttribute('aria-valuetext',percent+'% current '+revision+', '+(100-percent)+'% Vincy Design');
    $('divider').hidden=tools.hidden||mode!=='split';
    for(const button of views)button.setAttribute('aria-pressed',button.dataset.version===mode);
    redraw();
  }
  function hash(value){
    if(value===location.hash)return;
    try{history.replaceState(null,'',location.pathname+location.search+value);}catch{}
  }
  function sync(){
    const view=destination();
    hash('#changes'+(mode==='split'?'':'/'+mode)+(view?'/'+view:''));
  }
  function open(view='',version='split'){
    suspend();
    tools.hidden=false;
    $('compareOptions').append($('gatePreview'),$('curtains'));
    $('top').hidden=true;
    $('changes').setAttribute('aria-expanded',true);
    document.body.classList.add('comparing');
    list.open=false;
    mode=version;
    select(mode);
    split.value='50';
    if(view)goTo(view);
    sync();
    update();
    const focus=view==='rooms'?$('places').querySelector('[data-close]'):views.find(button=>button.dataset.version===mode);
    focus.focus({preventScroll:true});
  }
  function close(restore=true){
    list.open=false;
    tools.hidden=true;
    $('previewOptions').append($('gatePreview'),$('curtains'));
    select('current');
    if(!$('places').hidden)suspend();
    $('top').hidden=false;
    $('changes').setAttribute('aria-expanded',false);
    document.body.classList.remove('comparing');
    update();
    if(restore){
      const view=destination();
      hash(view?'#'+view:'');
      $('changes').focus({preventScroll:true});
    }
  }
  for(const button of views)button.onclick=()=>{
    mode=button.dataset.version;
    select(mode);
    sync();
    if(mode==='split')split.value='50';
    list.open=false;
    update();
  };
  split.oninput=update;
  $('changes').hidden=false;
  $('changes').onclick=()=>open();
  $('endCompare').onclick=()=>close();

  const label=distinct?(changes.length?changes.length+' pending':'Review proposal'):'Up to date';
  $('sameDesign').hidden=!!(changes.length||approved.length);
  list.hidden=!changes.length&&!approved.length;
  $('revisionCount').textContent=label+' · '+approved.length+' accepted';
  const entries=$('revisionList');
  const heading=text=>{
    const el=document.createElement('strong');
    el.textContent=text;entries.append(el);
  };
  function add({title,detail,view},version){
    const item=document.createElement('button'),name=document.createElement('b'),note=document.createElement('small');
    name.textContent=title;
    note.textContent=detail;
    item.append(name,note);
    item.onclick=()=>open(view,version);
    entries.append(item);
  }
  if(changes.length){
    heading('Proposed for review'+(distinct?' · '+__VINCY__.model.revision:''));
    if(__FRONTAGE__){
      const yard=document.createElement('a');
      yard.href=location.protocol==='file:'?'https://jedix420.github.io/edencottage/frontage/':'./frontage/';
      yard.textContent='Compare yard and room sizes ↗';
      yard.target='_blank';yard.rel='noopener';entries.append(yard);
    }
    if(__AIRFLOW__){
      const airflow=document.createElement('a');
      airflow.href=location.protocol==='file:'?'https://jedix420.github.io/edencottage/airflow/':'./airflow/';
      airflow.textContent='Review airflow and storage ↗';
      airflow.target='_blank';airflow.rel='noopener';entries.append(airflow);
    }
    for(const change of changes)add(change,'vincy');
  }else if(!distinct)heading('No pending edits. Both views show '+revision+'.');
  const archive=document.createElement('a');
  archive.href=location.protocol==='file:'?'https://jedix420.github.io/edencottage/r03.html#changes':'./r03.html#changes';
  archive.textContent='Compare R03 with V03 ↗';
  archive.target='_blank';archive.rel='noopener';entries.append(archive);
  if(approved.length){
    const latest=approved.filter(c=>c.title.startsWith(revision+' ·'));
    heading('Accepted in '+revision);
    for(const change of latest)add(change,'current');
    if(latest.length)heading('Earlier decisions · later changes take precedence');
    for(const change of approved)if(!latest.includes(change))add(change,'current');
  }
  document.addEventListener('pointerdown',e=>{
    if(list.open&&!list.contains(e.target))list.open=false;
  });

  return {
    sync,
    get active(){return !tools.hidden;},
    get fraction(){
      if(tools.hidden||mode==='current')return 1;
      return mode==='vincy'?0:split.valueAsNumber/100;
    },
    escape(){
      if(list.open){list.open=false;list.querySelector('summary').focus();}
      else close();
    },
    route(slug){
      if(slug==='changes'||slug.startsWith('changes/')){
        const parts=slug.split('/').slice(1);
        const version=['current','vincy'].includes(parts[0])?parts.shift():'split';
        open(parts.join('/'),version);
      }else{
        if(!tools.hidden)close(false);
        goTo(slug);
      }
    }
  };
}
