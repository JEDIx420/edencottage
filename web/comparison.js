// One camera and one WebGL context. The divider only changes which pixels
// belong to each design, never the view's framing or the active floor.
const $=id=>document.getElementById(id);

export function comparison({changes,distinct,suspend,goTo,destination,redraw}){
  const tools=$('compareTools'),split=$('split'),list=$('revisions');
  const views=[...tools.querySelectorAll('[data-version]')];
  let mode='split';

  function update(){
    const percent=split.valueAsNumber;
    $('divider').style.setProperty('--cut',percent+'%');
    split.setAttribute('aria-valuetext',percent+'% current R03, '+(100-percent)+'% Vincy Design');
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
    hash('#changes'+(view?'/'+view:''));
  }
  function open(view=''){
    suspend();
    tools.hidden=false;
    $('top').hidden=true;
    $('changes').setAttribute('aria-expanded',true);
    document.body.classList.add('comparing');
    list.open=false;
    mode='split';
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
    if(mode==='split')split.value='50';
    list.open=false;
    update();
  };
  split.oninput=update;
  $('changes').hidden=false;
  $('changes').onclick=()=>open();
  $('endCompare').onclick=()=>close();

  $('sameDesign').hidden=!!changes.length;
  if(distinct)$('sameDesign').textContent='Comparing R03 with the working design';
  list.hidden=!changes.length;
  $('revisionCount').textContent=changes.length+' design change'+(changes.length===1?'':'s');
  for(const {title,detail,view} of changes){
    const item=document.createElement('button'),name=document.createElement('b'),note=document.createElement('small');
    name.textContent=title;
    note.textContent=detail;
    item.append(name,note);
    item.onclick=()=>open(view);
    $('revisionList').append(item);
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
        open(slug.slice('changes/'.length));
      }else{
        if(!tools.hidden)close(false);
        goTo(slug);
      }
    }
  };
}
