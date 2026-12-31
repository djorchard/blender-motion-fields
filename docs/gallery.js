"use strict";
const $ = id => document.getElementById(id);
const gallery = $('gallery'), detail = $('detail'), category = $('category'), search = $('search');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let playing = !reduced.matches, format = 'mp4', active = null, detailPlaying = true, detailFormat = format;
const featured = [
  'block-dissolve','fireworks','splash','radial-wipe','healing','venetian-blinds',
  'tornado','iris-wipe','waterfall','portal','linear-wipe','fire','vortex',
  'explosion','lightning','helix','bloom'
];
const ordered = [...featured.map(id=>effects.find(e=>e.id===id)), ...effects.filter(e=>!featured.includes(e.id))];
const visible = new Set();
const path = (id,ext) => 'media/'+id+'.'+ext;
const formats = (container,ext) => container.querySelectorAll('[data-format]').forEach(b=>b.setAttribute('aria-pressed', String(b.dataset.format===ext)));
let matches = ordered;
for(const group of [...new Set(effects.map(e=>e.group))].sort()) category.add(new Option(group,group));

function media(box,id,ext){
  if(box.dataset.ext===ext && box.dataset.id===id) return;
  const old = box.querySelector('video,img');
  if(old){
    if(old.tagName==='VIDEO'){old.pause();old.removeAttribute('src');old.load();}
    old.remove();
  }
  box.dataset.ext=ext;
  box.dataset.id=id;
  const item = document.createElement(ext==='mp4'?'video':'img');
  if(ext==='mp4'){
    item.muted=true;
    item.playsInline=true;
    item.loop=true;
    item.autoplay=true;
    item.poster=path(id,'webp');
    item.addEventListener('error',()=>{
      if(box.contains(item)) media(box,id,'gif');
    },{once:true});
  } else {
    item.alt='';
    item.loading = ext==='webp'?'lazy':'eager';
  }
  box.prepend(item);
  item.src=path(id,ext);
}
function refresh(card){
  const run = playing && !detail.open && !document.hidden && visible.has(card);
  media(card.querySelector('.art'),card.dataset.id,run ? format : 'webp');
}
const observer = new IntersectionObserver(entries=>{
  for(const entry of entries){
    if(!entry.target.isConnected) continue;
    if(entry.isIntersecting) visible.add(entry.target);
    else visible.delete(entry.target);
    refresh(entry.target);
  }
});
function sync(){
  formats(document.querySelector('.controls'),format);
  $('motion').textContent=playing?'Pause all':'Play all';
  visible.forEach(refresh);
}
function filter(){
  const query=search.value.trim().toLowerCase();
  matches=ordered.filter(e=>(!category.value || e.group===category.value) &&
    [e.name,e.preset,e.group,e.description].join(' ').toLowerCase().includes(query));
  observer.disconnect();
  visible.clear();
  gallery.replaceChildren();
  $('total').textContent=matches.length ? matches.length+' effect'+(matches.length===1?'':'s') : 'No effects found';
  $('clear').hidden=!(category.value || query);
  for(const e of matches){
    const card=document.createElement('a');
    card.href='#'+e.id;
    card.dataset.id=e.id;
    card.className='card';
    card.innerHTML='<div class="art"><span class="tag"></span></div><div class="info"><b></b><span aria-hidden="true">↗</span></div>';
    card.querySelector('.tag').textContent=e.group;
    card.querySelector('b').textContent=e.name;
    card.setAttribute('aria-label','Preview '+e.name);
    gallery.append(card);
    refresh(card);
    observer.observe(card);
  }
}

function showMedia(){
  formats(detail,detailFormat);
  media($('viewer'),active.id,detailPlaying?detailFormat:'webp');
  $('toggle').textContent=detailPlaying?'Pause':'Play';
  $('download').href=path(active.id,detailFormat);
  $('download').textContent='Download '+detailFormat.toUpperCase()+' ↓';
}
function route(){
  const e=effects.find(item=>item.id===location.hash.slice(1));
  if(!e){
    if(detail.open)detail.close();
    return;
  }
  active=e;
  if(!detail.open){
    detailFormat=format;
    detailPlaying=!reduced.matches;
    detail.showModal();
    sync();
  }
  $('name').textContent=e.name;
  document.title=e.name+' | Blender Motion Fields';
  $('group').textContent=e.group.toUpperCase()+' / BLENDER 5.2';
  $('description').textContent=e.description + (e.group==='Transitions'
    ? ' Build on static text, curves or meshes. Hide the originals and use Rendered view.'
    : '');
  $('recipe').textContent=e.preset?'Motion Fields › Load Preset › '+e.preset : 'Motion Fields › Effect › '+e.name;
  $('share').textContent='Copy link';
  showMedia();
  detail.scrollTop=0;
}
function step(dir){
  const list=matches.includes(active)?matches:ordered;
  const next=list[(list.indexOf(active)+dir+list.length)%list.length];
  history.replaceState(null,'','#'+next.id);
  route();
}
$('next').onclick=()=>step(1);
$('prev').onclick=()=>step(-1);
$('close').onclick=()=>detail.close();
detail.addEventListener('click',event=>{
  if(event.target===detail){
    const r=detail.getBoundingClientRect();
    if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)detail.close();
  }
});
detail.addEventListener('close',()=>{
  if(detail.open)return;
  history.replaceState(null,'',location.pathname+location.search);
  document.title='Effect library | Blender Motion Fields';
  $('viewer').replaceChildren();
  delete $('viewer').dataset.id;
  active=null;
  sync();
});
detail.addEventListener('keydown',event=>{
  if(event.key==='ArrowRight')step(1);
  if(event.key==='ArrowLeft')step(-1);
});
$('share').onclick=async()=>{
  try{await navigator.clipboard.writeText(location.href);$('share').textContent='Copied!';}
  catch{window.prompt('Copy this link',location.href);}
};
$('motion').onclick=()=>{playing=!playing;sync();};
$('toggle').onclick=()=>{detailPlaying=!detailPlaying;showMedia();};
for(const b of document.querySelectorAll('[data-format]')){
  b.onclick=()=>{
    if(detail.contains(b)){detailFormat=b.dataset.format;detailPlaying=true;showMedia();}
    else{format=b.dataset.format;playing=true;sync();}
  };
}
search.oninput=filter;
category.onchange=filter;
$('clear').onclick=()=>{search.value='';category.value='';filter();search.focus();};
document.addEventListener('visibilitychange',sync);
window.addEventListener('hashchange',route);
filter();
sync();
route();
