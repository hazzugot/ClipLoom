'use strict'
const $ = id => document.getElementById(id)
const all = (s,root=document) => [...root.querySelectorAll(s)]
const esc = x=>String(x??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const palette=['#b9f56a','#78e5ff','#ffc36a','#c9adff','#ff9ba6']
const colors=['Lime','Sky','Amber','Lilac','Rose']
const styles={highlights:'Highlights',gameplay:'Gameplay',build:'Behind the scenes',mailbox:'Mailbox · Reveal',mailroute:'Mailbox · Route',mailbuild:'Mailbox · Upgrades',obby:'Obstacle course',tip:'Gameplay tip',challenge:'Challenge'}
const platforms={tiktok:'TikTok',instagram:'Instagram Reels',facebook:'Facebook Reels',youtube:'YouTube Shorts'}
const categories={'20':'Gaming','22':'People & Blogs','24':'Entertainment','26':'Howto & Style','27':'Education','28':'Science & Technology'}
const symbols={
 plus:'M12 5v14M5 12h14',arrow:'M4 12h15m-6-6 6 6-6 6',back:'M20 12H5m6 6-6-6 6-6',edit:'M4 20h4L20 8l-4-4L4 16v4ZM13 7l4 4',
 create:'M10 4l2.3 6.2L19 13l-6.7 2.4L10 22l-2.4-6.6L1 13l6.6-2.8L10 4ZM19 1v6m-3-3h6',
 library:'M3 7h18v14H3zM7 3h10M10 11l5 3-5 3z',planner:'M3 5h18v16H3zM3 10h18M7 3v4m10-4v4M7 14h2m3 0h2m-7 3h2',
 accounts:'M9 15l6-6m-4-2 2-2a4.25 4.25 0 0 1 6 6l-2 2m-4 4-2 2a4.25 4.25 0 0 1-6-6l2-2',
 settings:'M3 7h10m5 0h3M3 17h3m5 0h10M13 7a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0M6 17a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0',
 upload:'M12 15V3m-5 5 5-5 5 5M4 14v6h16v-6',download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',check:'M4 12l5 5L20 6',close:'M6 6l12 12M6 18 18 6',help:'M22 12a10 10 0 1 1-20 0a10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3c-1 .4-1 1-1 2m0 3h.1',play:'M6 4l13 8-13 8z',stats:'M4 19v-6m7 6V4m7 15V9',down:'M6 9l6 6 6-6',
 tiktok:'M14 18V3q1 5 6 5M14 16a5 5 0 1 1-5-5', instagram:'M8 3h8q5 0 5 5v8q0 5-5 5H8q-5 0-5-5V8q0-5 5-5M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0m1-5h.2',facebook:'M14 22V8q0-4 5-4h-3q-5 0-5 5v13M8 12h10',youtube:'M6 5h12q4 0 4 4v6q0 4-4 4H6q-4 0-4-4V9q0-4 4-4m4 4 5 3-5 3z'}
const icon=k=>`<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${symbols[k]}"/></svg>`
const logo=`<div class="logo"><svg viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="13" fill="#5538da"/><path d="M10 10h8l10 10-10 10h-8l10-10Z" fill="#fff"/><circle cx="28" cy="11" r="4" fill="#d3fd86"/></svg>Cliploom</div>`
const mark=s=>`<span class="network ${esc(s)}">${icon(s)}</span>`
const link=(url,label)=>`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)} ↗</a>`
const btn=(action,label,cls='',arg='')=>`<button type="button" class="${cls}" data-do="${action}" data-arg="${esc(arg)}">${label}</button>`
const options=(list,value)=>Object.entries(list).map(([id,name])=>`<option value="${esc(id)}" ${id===value?'selected':''}>${esc(name)}</option>`).join('')
const date=x=>new Date(x).toLocaleString([], {dateStyle:'medium',timeStyle:'short'})
const checked=q=>all(q+':checked').map(e=>e.value)
const asLocal=x=>new Date(x.getTime()-x.getTimezoneOffset()*60000).toISOString().slice(0,16)
const tabs={create:'Create',library:'Library',planner:'Planner',accounts:'Social accounts',stats:'Performance',settings:'Channel settings',help:'Quick guide'}
let spaces=[],id='',data,tab='create',jobTimer,timeout,chosen=[],editName='',busy=false,dirty=false,plan=null,queue=null,uploading=false
const channel=()=>data.profile
const clip=name=>data.videos.find(v=>v.name===name)
const url=(kind,name)=>id+'/'+kind+'/'+encodeURIComponent(name)
const acct=()=>data.connection
const show=(msg,error=false)=>{
  clearTimeout(timeout)
  ;($('dialog').open?$('dialog'):document.body).append($('notice'))
  const box=$('notice');box.hidden=false;box.textContent=msg;box.className=error?'error':''
  timeout=setTimeout(()=>box.hidden=true,error?12000:4300)
}
async function request(path,body){
  const res=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const result=await res.json().catch(()=>({error:'Restart Cliploom and open the new local address.'}))
  if(!res.ok)throw Error(result.error||'Check your connection and try again.')
  return result
}
const api=(action,payload={})=>request(id+'/action',{...payload,action})
async function refresh(){data=await request(id+'/data')}
const close=()=>{document.body.append($('notice'));$('dialog').close();$('dialog').replaceChildren();plan=null}
function modal(html){
  document.body.append($('notice'));$('notice').hidden=true
  $('dialog').innerHTML=`<div class="bar"><span class="eyebrow">Cliploom</span>${btn('close',icon('close')+'<span class="sr">Close</span>','icon')}</div>${html}`
  if(!$('dialog').open)$('dialog').showModal()
  $('dialog').scrollTop=0
}
function intro(){
  $('app').innerHTML=`<div class="onboard">${logo}<main class="welcome">
  <div class="art" aria-hidden="true"><div class="photo left"></div><div class="photo right"></div><div class="photo centre"><svg viewBox="0 0 130 166"><rect width="130" height="166" fill="#a7e4ff"/><circle cx="95" cy="43" r="23" fill="#ffed9c"/><path fill="#558563" d="M0 81Q42 55 130 104V166H0"/><path fill="#baf584" d="M0 116Q96 56 130 86V166H0"/><path fill="#fff4cc" d="M58 166Q14 120 96 98Q56 114 97 166Z"/><circle cx="65" cy="82" r="24" fill="#17152f"/><path d="M59 71l17 11-17 11Z" fill="white"/></svg></div><b>✦</b><em>✦</em></div>
  <h1>Start your first channel</h1><p>Turn recordings into short videos, fine-tune the details and schedule posts across your social accounts.</p>
  ${btn('new','Start '+icon('arrow'),'primary large')}
  <div class="foot">No sign-in needed to create videos</div>${spaces.length?btn("open","Open previous projects","ghost","legacy"):""}<div>${btn("quit","Quit","linkbtn")}</div></main></div>`
}
function fields(p={}){
  const color=p.accent||palette[0]
  return `<label>Channel name<input id="name" maxlength="24" value="${esc(p.name)}" placeholder="e.g. Postbox Club" autocomplete="off"></label>
   <p class="hint">This name appears on your videos. You can change it later.</p>
   <label>Default video style<select id="format">${options(styles,p.style||'highlights')}</select></label>
   <fieldset><legend>Caption highlight</legend><div class="row">${palette.map((hex,i)=>`<label class="swatch tone${i}"><input type="radio" name="accent" value="${hex}" aria-label="${colors[i]}" ${color===hex?'checked':''}>${icon('check')}</label>`).join('')}</div></fieldset>`
}
function newChannel(){
  $('app').innerHTML=`<div class="onboard">${logo}<main class="wizard"><div class="eyebrow">Step 1 of 2</div><h1>Make it yours</h1><p>One channel groups videos and social accounts for one project or brand.</p>${fields()}<div class="bar bottom">${btn('cancelNew','Back','ghost')}${btn('saveProfile','Create channel '+icon('arrow'),'primary','new')}</div></main></div>`
  $('name').focus()
}
function setup(){
  $('app').innerHTML=`<div class="onboard">${logo}<main class="wizard"><span class="eyebrow">Step 2 of 2 · ${esc(channel().name)}</span><h1>Where will you post?</h1>
  <p>Connect your accounts through Buffer to schedule posts here. You can also edit and download your videos without an account.</p>
  <div class="netlist">${Object.entries(platforms).map(([k,title])=>`<div class="row">${mark(k)}${title}</div>`).join('')}</div>
  ${btn('go','Set up social accounts '+icon('arrow'),'primary wide','accounts')}${btn('go','Skip for now · Start creating','ghost wide','create')}</main></div>`
}
const avatar=p=>`<span class="avatar tone${Math.max(0,palette.indexOf(p.accent))}">${esc(p.name[0].toUpperCase())}</span>`
function go(next,html=''){
  tab=next
  const p=channel()
  $('app').innerHTML=`<div class="layout"><aside>${logo}
   <button class="switch" data-do="switch">${avatar(p)}<span>${esc(p.name)}</span>${icon('down')}</button>
   <nav>${Object.entries(tabs).map(([k,t])=>btn('go',icon(k)+t,'navbtn '+((k===tab||(tab==='edit'&&k==='library'))?'active':''),k)).join('')}</nav>
   <div class="local"><span></span> On this device ${btn("quit","Quit","linkbtn")}</div></aside>
   <main class="work"><div id="progress" hidden></div><div id="page">${html||({create,library,accounts,planner,stats,settings,help})[tab]()}</div></main></div>`
  if(tab==='create')dropEvents()
  window.scrollTo(0,0)
  if(data.job.running)watch()
}
const heading=(title,sub='',actions='')=>`<div class="bar head"><div><h1>${esc(title)}</h1>${sub?`<p>${esc(sub)}</p>`:''}</div>${actions}</div>`
function switcher(){
  modal(`<h2>Your channels</h2><p>Each channel has its own videos and connected accounts.</p>${spaces.map(p=>btn('open',avatar(p)+' '+esc(p.name)+(p.id===id?icon('check'):''),'wide choose',p.id)).join('')}${btn('new',icon('plus')+' New channel','primary wide')}`)
}
async function openChannel(next,first=false){
  clearTimeout(jobTimer);queue=null;chosen=[];editName='';dirty=false
  id=next;await refresh();localStorage.setItem('cliploom.channel',id)
  if(first)setup();else go('create')
}
function create(){
  const p=channel()
  return heading('Create a video','Add a recording. Automate will choose the cuts and write a first draft.')+
  `<div class="columns"><article class="panel">
  <input type="file" accept="video/mp4,.mp4" id="picker" multiple hidden>
  <button id="drop" data-do="browse"><span class="dropicon">${icon('upload')}</span><strong>Drop your MP4 here</strong><span>or <u>browse files</u> on your computer</span><small>4 seconds to 2 hours · Up to 4 GiB per video</small></button>
  <div id="selection">${fileSelection()}</div>
  <div class="picks"><label>Video style<select id="format">${options(styles,p.style)}</select></label><label>Topic <small>Optional</small><input id="topic" placeholder="A new update, a secret path…" maxlength="50"></label></div>
  <div class="bar voice">${voiceToggle()}<small>Vertical · Up to 24s</small></div>
  ${btn('automate',icon('create')+' Automate','primary large wide')}
  <p class="hint center">Creates a private draft for each file. Nothing gets posted.</p>
  </article><div class="stack"><article class="panel compact"><h2>Social accounts</h2>${accountSummary()}${btn('go',acct().selected.length?'Manage accounts':'Connect accounts','wide','accounts')}</article>
  <article class="panel compact guide"><h2>How it works</h2><ol><li>Choose one or more videos.</li><li>Preview the automatic edit and tweak the clips.</li><li>Download or schedule the final version.</li></ol>
  ${btn('sample',icon('play')+' Try a sample video','ghost')}</article></div></div>
  ${data.videos.length?`<div class="bar sectiontitle"><h2>Recent videos</h2>${btn('go','View library '+icon('arrow'),'ghost','library')}</div>${cards(data.videos.slice(0,4))}`:''}`
}
function voiceToggle(enabled=false){
  return data.voice?`<label class="row"><input type="checkbox" id="voice" ${enabled?'checked':''}>George narration</label>`:btn('voiceInfo','Add offline narration','linkbtn')
}
function fileSelection(){
  return `<div class="bar">${data.files.length?btn('sources','Choose existing footage','linkbtn'):''}<small id="upload"></small></div>
  ${chosen.map((f,i)=>`<div class="file bar"><span>${esc(data.files.find(q=>q.file===f)?.name||f)}</span>${btn('remove',icon('close')+'<span class="sr">Remove</span>','icon',i)}</div>`).join('')}`
}
function updateFiles(){
  $('selection').innerHTML=fileSelection()
  const b=document.querySelector('[data-do="automate"]')
  b.disabled=!chosen.length||uploading||data.job.running
  b.innerHTML=icon('create')+' Automate'+(chosen.length>1?' '+chosen.length+' videos':'')
}
function dropEvents(){
  updateFiles()
  $('picker').onchange=ev=>importFiles([...ev.target.files])
  const box=$('drop')
  box.ondragover=ev=>{ev.preventDefault();box.classList.add('over')}
  box.ondragleave=()=>box.classList.remove('over')
  box.ondrop=ev=>{ev.preventDefault();box.classList.remove('over');importFiles([...ev.dataTransfer.files])}
}
async function importFiles(files){
  if(uploading)return
  uploading=true;updateFiles()
  try{
    if(files.length+chosen.length>10)throw Error('Choose up to ten files.')
    for(const file of files){
      if(!/\.mp4$/i.test(file.name))throw Error('Choose a .mp4 video.')
      $('upload').textContent='Importing '+file.name+'…'
      const res=await fetch(id+'/import',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-File-Name':encodeURIComponent(file.name)},body:file})
      const value=await res.json()
      if(!res.ok)throw Error(value.error)
      if(!chosen.includes(value.file))chosen.push(value.file)
    }
  }catch(e){show(e.message,true)}
  finally{uploading=false;$('picker').value='';await refresh();updateFiles()}
}
function accountSummary(){
  if(!acct().selected.length)return `<div class="row nets">${Object.keys(platforms).map(mark).join('')}</div><p>Link your channels through Buffer when you’re ready to schedule.</p>`
  return acct().selected.map(a=>`<div class="row networkrow">${mark(a.service)}${esc(a.name)}</div>`).join('')+`<small>${acct().active?'Connected this session':'Saved accounts · Unlock to schedule'}</small>`
}
async function launch(action,payload={}){
  data.job=await api(action,payload)
  if(tab==='edit'&&action==='revise')dirty=false
  watch()
}
function watch(){
  clearTimeout(jobTimer)
  const bar=$('progress')
  if(!bar)return
  bar.hidden=false;bar.textContent=data.job.stage||'Finishing…'
  all('[data-do="automate"],[data-do="render"],[data-do="sample"]').forEach(el=>el.disabled=true)
  const current=id
  jobTimer=setTimeout(async()=>{
    try{
      const j=await request(current+'/job')
      if(id!==current)return
      data.job=j
      if(j.running)return watch()
      bar.hidden=true
      await refresh()
      if(j.error){if(tab==='edit'&&j.action==='revise')dirty=true;show(j.error,true);if(tab==='create')updateFiles();all('[data-do="render"],[data-do="sample"]').forEach(el=>el.disabled=false);return}
      if(j.action==='voice'){show('George is ready.');if(tab==='create')go('create');else if(tab==='edit')show('George is ready. Reopen this edit to choose narration.');else go(tab);return}
      if(j.action==='weekly'){go('library');return}
      chosen=[]
      if(j.result&&!dirty&&!$('dialog').open&&['create','edit','library'].includes(tab))editor(j.result)
      else show('Video ready in Library.')
    }catch(e){show('Connection interrupted. Reopen Cliploom to check the library.',true)}
  },1300)
}


function cards(items,select=false){
  return `<div class="cards">${items.map(v=>`<article class="tile">
  <button class="thumb" data-do="edit" data-arg="${esc(v.name)}">${v.poster?`<img src="${url('cover',v.name)}" alt="">`:''}<span>${icon('play')}</span><small>${v.p.clips.length*4}s</small></button>
  <div><small>${v.sample?'Sample · ':''}Version ${v.p.revision} · ${v.p.width}p</small>
  ${btn('edit',esc(v.p.title),'titlebtn',v.name)}
  ${select?`<label class="row"><input type="checkbox" class="pick" value="${esc(v.name)}">Select</label>`:''}</div></article>`).join('')}</div>`
}
function empty(title,text,action='create'){
  return `<article class="panel empty">${icon('library')}<h2>${title}</h2><p>${text}</p>${btn('go',tabs[action],'primary',action)}</article>`
}
function library(){
  return heading('Library','Every finished version stays here.',btn('go',icon('plus')+' New video','primary','create'))+
    (!data.videos.length?empty('No videos yet','Add footage or try the sample to make your first edit.'):
    `<div class="bar tools"><small>Check videos in the order you want.</small><div class="row">${btn('weekly','Make a compilation')}${btn('schedule',icon('planner')+' Schedule selected','primary')}</div></div>${cards(data.videos,true)}`)+
    (data.editions.length?'<h2 class="sectiontitle">Weekly videos</h2>'+data.editions.map(w=>`<details class="panel"><summary>${esc(w.title)}</summary><video src="${url('week',w.name)}" controls preload="none"></video><p class="lines">${esc(w.description)}</p><a href="${url('week',w.name)}" download="${esc(w.name)}.mp4">Download weekly video</a></details>`).join(''):'')
}
const picks=()=>all('.pick:checked').sort((a,b)=>Number(a.dataset.order)-Number(b.dataset.order)).map(e=>e.value)
function clipRow(c,i){
  return `<div class="scene"><div class="bar"><b>Clip ${i+1}</b><div class="row">${btn('up','↑','mini')+btn('down','↓','mini')+btn('removeClip','Remove','mini')}</div></div>
  <div class="fields"><label>Start in seconds<input class="start" type="number" min="0" step="0.01" value="${esc(c.start)}"></label>
  <label>Framing<select class="crop">${options({fit:'Show all',left:'Crop left',center:'Crop centre',right:'Crop right'},c.mode==='fit'?'fit':c.focus===0?'left':c.focus===1?'right':'center')}</select></label></div>
  <div class="row">${btn('seek','See source','mini')+btn('cue','Use playhead','mini')}</div>
  <label>Heading<input class="heading" maxlength="24" value="${esc(c.heading)}"></label>
  <label>Caption & narration<input class="line" maxlength="88" value="${esc(c.text)}"></label></div>`
}
function editor(name){
  const v=clip(name)
  if(!v)return go('library')
  const p=v.p
  const linked=data.files.some(f=>f.file===p.source)
  editName=name;dirty=false
  const downloads=[['film','mp4','Video'],['subtitles','srt','Subtitles'],['copy','txt','Caption']].map(([route,ext,label])=>`<a href="${url(route,name)}" download="${esc(name)}.${ext}">${label}</a>`).join('')
  go('edit',heading('Review your edit',`Version ${p.revision} · ${p.clips.length*4} seconds · ${p.width}p`,btn('go',icon('back')+' Library','ghost','library'))+
   `<div class="editgrid"><div class="stack sticky"><article class="panel preview">
    <video id="output" src="${url('film',name)}" controls playsinline preload="metadata"></video>
    <div class="downloads">${icon('download')}${downloads}</div>
    ${v.sample?'<p>Sample only · Use your recording to publish.</p>':''}
    ${btn('schedule',v.sample?'Preview a schedule':'Schedule video '+icon('arrow'),'primary wide',name)}
    </article></div>
    <article class="panel editform" id="editform"><h2>Make adjustments</h2>
    <p id="changeHint">Save a new version to see your changes.</p>
    <label>Video title<input id="title" value="${esc(p.title)}" maxlength="95"></label>
    <label>Post caption<textarea rows="3" id="description" maxlength="1800">${esc(p.description)}</textarea></label>
    <label>Hashtags · up to five<input id="tags" value="${esc(p.tags.join(' '))}"></label>
    <div class="bar voice">${voiceToggle(p.voice)}<label>Size<select id="width">${options({'540':'540p draft','720':'720p','1080':'1080p'},String(p.width))}</select></label></div>
    ${linked?`<details open><summary>Adjust clips</summary><div class="source"><video id="source" src="${url('in',p.source)}" muted controls playsinline preload="metadata"></video></div>
    <p>Pause the recording at the start you want, then use the playhead. Each clip runs for four seconds.</p>
    <div id="scenes">${p.clips.map(clipRow).join('')}</div>
    ${btn('render','Save new version','primary large wide')}</details>`:'<p>This version has no linked recording. Start a new edit with the original MP4 in Create.</p>'}
    </article></div>`)
}
function changed(){dirty=true;$('changeHint').textContent='Unsaved changes · Save a new version before scheduling.'}
function saveEdit(){
  const clips=all('.scene').map(el=>{
    const val=c=>el.querySelector('.'+c).value
    const crop=val('crop'),start=+val('start')
    if(start<0||start+4>$('source').duration+.01)throw Error('Each start needs four seconds of footage.')
    return {heading:val('heading'),text:val('line'),start,mode:crop==='fit'?'fit':'crop',focus:crop==='left'?0:crop==='right'?1:.5}
  })
  const project={title:$('title').value,description:$('description').value,tags:$('tags').value.trim().split(/\s+/).map(t=>t.replace(/^#/,'')),width:+$('width').value,voice:!!$('voice')?.checked,clips}
  return launch('revise',{name:editName,project})
}
const bufferPage='https://publish.buffer.com/'
const connectHelp='https://support.buffer.com/en-us/articles/connecting-your-channels-to-buffer-HvWLgAJvL9'
const how={
 tiktok:'Sign into the right TikTok profile. In Buffer choose TikTok and authorise the account. Check automatic publishing is available.',
 instagram:'Use your Instagram Business or Creator profile for automatic Reels. Select Instagram in Buffer and complete the requested permissions.',
 facebook:'Sign in as an admin with full control of the Page. Choose Facebook in Buffer and select your Page. Personal profiles cannot be used.',
 youtube:'Use the Google account that owns the YouTube channel. Choose YouTube in Buffer, check the channel name and allow access for Shorts.'
}
function accounts(){
  const c=acct()
  return heading('Social accounts','Choose where '+channel().name+' can post.')+`<div class="columns">
  <div class="stack">
  <article class="panel"><small class="eyebrow">1 · Link your profiles</small><h2>Connect in Buffer</h2>
  <p>Sign in to the social profile you want. ${link(bufferPage,'Open Buffer')}, choose <b>+ New → Connect a New Channel</b>, select a network and approve access there. Repeat for each profile.</p>
  ${Object.keys(platforms).map(s=>`<details class="instructions"><summary>${mark(s)} ${platforms[s]} ${icon('down')}</summary><p>${how[s]}</p></details>`).join('')}
  <p>${link(connectHelp,'Buffer’s illustrated setup guide')}</p></article>
  <article class="panel"><small class="eyebrow">2 · Authorise this device</small><h2>Link Buffer to Cliploom</h2>
  <p>Open ${link('https://publish.buffer.com/settings/api','Buffer API settings')} and create a key for your own organisation. Allow account, channel and post reads, post creation, and asset reads and uploads.</p>
  <p>Sign in on each network’s own site. Only paste your Buffer API key here.</p>
  <label>Buffer API key<input type="password" id="secret" autocomplete="off" spellcheck="false" placeholder="Enter your own key"></label>
  <div class="row bottom">${btn('connect','Find my accounts','primary')}${c.remember?btn('unlock','Use saved key'):''}</div></article>
  ${c.orgs.length?`<article id="targets" class="panel"><small class="eyebrow">3 · Choose destinations</small><h2>Save your accounts</h2>
   <label>Buffer organisation<select id="org">${options(Object.fromEntries(c.orgs.map(o=>[o.id,o.name])),c.current)}</select></label>
   ${c.choices.length?c.choices.map(a=>`<label class="target"><input type="checkbox" value="${esc(a.id)}" class="destination" ${a.eligible?(c.selected.some(x=>x.id===a.id)?'checked':''):'disabled'}>${mark(a.service)}<span>${esc(a.name)}<small>${platforms[a.service]} ${a.eligible?'':'· Check permissions, queue or account type'}</small></span></label>`).join(''):'<p>No supported accounts in this organisation. Connect one in Buffer then refresh.</p>'}
   ${btn('refreshAccounts','Refresh accounts','linkbtn')}
   <label class="row voice"><input type="checkbox" id="remember" ${c.remember?'checked':''}>Save this key in my system keyring</label><p class="hint">Otherwise the key lasts until the app server stops or you lock it.</p>
   ${btn('link','Save accounts','primary wide')}</article>`:''}
  </div><div class="stack sticky"><article class="panel compact"><h2>${esc(channel().name)}</h2>
  ${c.selected.length?`<p>${esc(c.organization)}</p>${accountSummary()}${!c.active&&c.remember?btn('unlock','Unlock saved key','primary wide'):''}${btn('disconnect','Disconnect','ghost wide')}`:'<p>No accounts linked yet. You can still make videos and download them.</p>'}
  ${c.orgs.length?btn('lock','Lock this session','wide'):''}
  ${btn('go','Create a video '+icon('arrow'),'primary wide','create')}</article>
  <article class="panel compact"><h3>Prefer manual posting?</h3><p>Choose a video in Library. Download its MP4 and caption, then upload them in your usual app.</p></article></div></div>`
}


function planner(){
  const c=acct()
  return heading('Planner','Times are shown in '+Intl.DateTimeFormat().resolvedOptions().timeZone+'.',btn('go','Choose videos '+icon('arrow'),'primary','library'))+
  `<article class="panel"><div class="bar"><h2>Buffer queue</h2>${c.active?btn('queue','Refresh queue'):btn('go','Connect accounts','','accounts')}</div>
   ${queue?queue.items.map(item=>`<div class="target">${mark(item.account.service)}<div><strong>${esc(item.account.name)} · ${item.dueAt?date(item.dueAt):'No date'}</strong><small>${esc(item.status)}</small><p>${esc(item.text)}</p></div></div>`).join('')+(queue.more?'<p>Showing up to 50 items. Open Buffer to see more.</p>':'')+(!queue.items.length?'<p>No pending posts for these accounts.</p>':''):'<p>Refresh for pending posts across saved accounts.</p>'}
   <p>${link(bufferPage,'Change or cancel a scheduled post in Buffer')}</p></article>
   <h2 class="sectiontitle">Scheduling history</h2>
   ${data.history.length?`<div class="panel"><p>These are local receipts. Check Buffer for current delivery status.</p>${data.history.map(r=>`<div class="target">${mark(r.service)}<div><b>${esc(r.account)} · ${date(r.due)}</b><small>${esc(clip(r.film)?.p.title||r.film)}</small><p>${r.id?'Schedule verified · '+esc(r.id):'Unconfirmed · Check Buffer before continuing'}</p></div></div>`).join('')}</div>`:empty('No schedules yet','Select a finished video from Library to preview a plan.','library')}`
}
let scheduleNames=[],live=false
function schedule(names){
  if(!names.length)throw Error('Choose at least one video first.')
  if(dirty)throw Error('Save your changes before scheduling.')
  scheduleNames=names
  const c=acct()
  const ready=names.every(n=>!clip(n).sample&&clip(n).p.width>=720)
  live=!!(ready&&c.active&&c.selected.length)
  const targets=live?c.selected:Object.keys(platforms).map(service=>({service,id:service,name:'Offline preview'}))
  const initial=new Date(Date.now()+86400000);initial.setHours(18,0,0,0)
  const flag=(id,question)=>`<label id="group-${id}">${question}<select id="flag-${id}"><option value="">Choose…</option><option value="yes">Yes</option><option value="no">No</option></select></label>`
  modal(`<h2>${live?'Schedule videos':'Preview a schedule'}</h2>
   ${live?'<p>Choose accounts and times. You’ll confirm before anything is sent.</p>':`<p class="info">Practice only. ${ready?'Connect Buffer and save accounts to schedule real posts.':'Use your own videos at 720p or higher for real posts.'}</p>${ready?btn('go','Set up accounts','linkbtn','accounts'):''}`}
   <ol>${names.map(n=>`<li>${esc(clip(n).p.title)}</li>`).join('')}</ol>
   ${targets.map(a=>`<label class="target"><input type="checkbox" class="deliver" value="${esc(a.id)}" data-service="${a.service}" ${live?'':'checked'}>${mark(a.service)}<span>${platforms[a.service]}<small>${esc(a.name)}</small></span></label>`).join('')}
   <label>First post · ${esc(Intl.DateTimeFormat().resolvedOptions().timeZone)}<input type="datetime-local" id="start" value="${asLocal(initial)}"></label>
   ${names.length>1?'<label>Hours between videos<input id="spacing" value="24" min="1" max="720" type="number"></label>':''}
   <p>Leave at least 15 minutes. Each video goes to its selected accounts at the same time.</p>
   <h3>Disclosures for these videos</h3><p>Use separate schedules if the answers differ.</p>
   ${flag('ai','Disclose AI-generated content?')+flag('kids','YouTube · Made for kids?')+flag('own','TikTok · Promotes your own brand or game?')+flag('sponsor','TikTok · Paid third-party promotion?')}
   <label id="yt-category">YouTube category<select id="category">${options(categories,['highlights','build'].includes(channel().style)?'22':'20')}</select></label>
   ${btn('prepare','Review posts '+icon('arrow'),'primary wide')}`)
  flags()
}
function flags(){
  const destinations=all('.deliver:checked').map(x=>x.dataset.service)
  $('yt-category').hidden=!destinations.includes('youtube')
  for(const k of ['kids','own','sponsor'])$('group-'+k).hidden=!destinations.includes(k==='kids'?'youtube':'tiktok')
}
let readyRequest
async function prepare(){
  const answers={}
  for(const k of ['ai','kids','own','sponsor']){
    if($('group-'+k).hidden)continue
    const v=$('flag-'+k).value
    if(!v)throw Error('Please answer the disclosure questions.')
    answers[k]=v==='yes'
  }
  if(!checked('.deliver').length||!$('start').value)throw Error('Choose an account and a date.')
  readyRequest={live,category:$('category').value,names:scheduleNames,ids:checked('.deliver'),flags:answers,start:new Date($('start').value).toISOString(),hours:Number($('spacing')?.value||24)}
  const result=await api('plan',readyRequest)
  modal(`<h2>Review ${result.rows.length} posts</h2><p>${live?'Edit each caption before the final check.':'Offline rehearsal. These example accounts receive nothing.'}</p>${result.rows.map(r=>`<div class="post"><div class="row">${mark(r.account.service)} <b>${esc(r.account.name)}</b></div><small>${date(r.post.dueAt)} · ${esc(clip(r.film).p.title)}</small>
  <label>${platforms[r.account.service]} caption<textarea rows="4" class="copy" data-film="${esc(r.film)}" data-service="${esc(r.account.id)}" maxlength="2200">${esc(r.post.text)}</textarea></label></div>`).join('')}
  ${btn('finalPlan',live?'Check final schedule':'See preview','primary wide')+btn('scheduleBack','Change times or accounts','ghost wide')}`)
}
async function finalPlan(){
  const copies={}
  for(const field of all('.copy')){
    const {film,service}=field.dataset
    copies[film]??={};copies[film][service]=field.value
  }
  const result=await api('plan',{...readyRequest,copies})
  const labels={ai:'AI disclosure',kids:'Made for kids',own:'Own brand',sponsor:'Sponsored'}
  modal(`<h2>${live?'Confirm public schedule':'Schedule preview'}</h2>
   <p>${live?'The next button uploads the videos and schedules real, public posts through Buffer.':'Nothing has been sent or scheduled.'}</p>
   <p>${Object.entries(readyRequest.flags).map(([k,v])=>labels[k]+' · '+(v?'Yes':'No')).join(' / ')}</p>
   ${'kids' in readyRequest.flags?'<p>YouTube · '+categories[readyRequest.category]+'</p>':''}
   ${result.rows.map(r=>`<div class="post"><div class="row">${mark(r.account.service)}<b>${esc(r.account.name)}</b> ${platforms[r.account.service]}</div><small>${date(r.post.dueAt)} · ${esc(clip(r.film).p.title)} · v${clip(r.film).p.revision}</small><p class="lines">${esc(r.post.text)}</p></div>`).join('')}
   ${live?btn('send','Schedule '+result.rows.length+' public post'+(result.rows.length>1?'s':''),'primary wide'):''}${btn('close',live?'Cancel':'Done','wide')}`)
  plan=result.token
}
function settings(){
  return heading('Channel settings','Updates apply to future renders.')+`<article class="panel narrow">${fields(channel())}${btn('saveProfile','Save settings','primary wide')}${btn('new',icon('plus')+' Create another channel','wide')}<details><summary>Local files</summary><p>Folder inside CliploomData</p><code>${id==='legacy'?'.':'channels/'+esc(id)}</code></details></article>`
}
function stats(){
  const rows=data.views
  return heading('Performance','Your local production and scheduling totals.')+`<div class="metrics">${[['Video versions',data.videos.length],['Connected accounts',acct().selected.length],['Schedules verified',data.history.filter(r=>r.id).length]].map(([t,n])=>`<div class="panel"><small>${t}</small><h2>${n}</h2></div>`).join('')}</div>
  <div class="panel"><h2>Audience analytics</h2><p>${link(bufferPage,'Open Buffer')} to view reach and engagement for connected accounts. The counts above track activity on this device.</p>
  ${rows.length?'<h3>YouTube public views · snapshots</h3>'+rows.map(([d,n])=>`<p>${esc(d)} · ${n??'Unavailable'}</p><meter value="${n||0}" max="${Math.max(1,...rows.map(v=>v[1]))}"></meter>`).join(''):''}</div>`
}
function help(){
  return heading('Quick guide')+`<div class="panel narrow guide"><h2>From footage to a post</h2>
  <ol><li>Choose <b>Create</b>. Drop up to ten MP4s into the editor. Each file makes one draft. Keep chat and personal details out of frame.</li>
  <li>Pick the style and select <b>Automate</b>. The app finds active four-second moments in order. It adds an instrumental track, replacing your recording’s audio. Narration is optional.</li>
  <li>Watch your cut. The script is a starting point based on the selected style. Check every line against the footage. Use <b>See source</b>, pause on a better moment and select <b>Use playhead</b>. Save a new version.</li>
  <li>Under <b>Social accounts</b>, follow the Buffer steps or download your video to post manually.</li>
  <li>Choose a video in <b>Library</b>. Schedule it, or check several in order. Confirm the times, captions and audiences. Check each receipt in <b>Planner</b>.</li></ol>
  <p>Buffer delivers confirmed schedules even after you close the app. If an upload stops, inspect the queue before trying again.</p>
  <h3>More than one brand?</h3><p>Click your channel name and choose New channel. Files and account selections stay separate.</p>
  ${btn('go','Open social setup','primary','accounts')}</div>`
}


async function handle(el){
  const action=el.dataset.do,arg=el.dataset.arg
  if(dirty&&['go','new','open','switch','edit'].includes(action)){
    if(!confirm('Discard unsaved changes to this edit?'))return
    dirty=false
  }
  if(action==='quit'){
    if(!confirm('Close Cliploom on this device and lock all sessions? Unsaved edits will be lost.'))return
    await request('app/action',{action:'quit'})
    dirty=false;clearTimeout(jobTimer)
    $('app').innerHTML='<div class="onboard"><h1>Cliploom is closed</h1><p>You can close this tab.</p></div>'
    return
  }
  if(action==='go'){close();if(id)await refresh();go(arg);return}
  if(action==='close'){close();return}
  if(action==='switch')return switcher()
  if(action==='new'){clearTimeout(jobTimer);close();newChannel();return}
  if(action==='open'){close();return openChannel(arg)}
  if(action==='cancelNew'){if(id)go('create');else intro();return}
  if(action==='saveProfile'){
    const p={name:$('name').value,style:$('format').value,accent:checked('input[name=accent]')[0]}
    if(arg==='new'){
      const created=await request('new/action',{...p,action:'create'})
      spaces=await request('spaces');await openChannel(created.id,true)
    }else{await api('profile',p);spaces=await request('spaces');await refresh();go('create');show('Channel updated.')}
    return
  }
  if(action==='browse')return $('picker').click()
  if(action==='remove'){chosen.splice(+arg,1);updateFiles();return}
  if(action==='sources')return modal(`<h2>Recordings</h2>${data.files.map(f=>`<label class="target"><input type="checkbox" value="${esc(f.file)}" class="sourcepick" ${chosen.includes(f.file)?'checked':''}>${esc(f.name)}</label>`).join('')}${btn('useFiles','Use selected files','primary wide')}`)
  if(action==='useFiles'){
    const files=checked('.sourcepick')
    if(files.length>10)throw Error('Choose up to ten videos.')
    chosen=files;close();updateFiles();return
  }
  if(action==='automate')return launch('batch',{files:chosen,topic:$('topic').value,style:$('format').value,voice:!!$('voice')?.checked})
  if(action==='sample')return launch('sample',{voice:!!$('voice')?.checked})
  if(action==='voiceInfo')return modal(`<h2>George · English narration</h2><p>Download the optional Kokoro model and voice pack to this device. Allow several GB for local dependencies and the timing model. Your videos stay here. Review the ${link('https://huggingface.co/hexgrad/Kokoro-82M','model terms')} first.</p>${btn('installVoice','Download & install','primary wide')}`)
  if(action==='installVoice'){close();return launch('voice')}
  if(action==='edit')return editor(arg)
  if(action==='render')return saveEdit()
  if(['up','down','removeClip','seek','cue'].includes(action)){
    const scene=el.closest('.scene'),start=scene.querySelector('.start')
    if(action==='seek'){$('source').pause();$('source').currentTime=Number(start.value);$('source').scrollIntoView({block:'nearest'});return}
    if(action==='cue')start.value=$('source').currentTime.toFixed(2)
    if(action==='up'&&scene.previousElementSibling)scene.previousElementSibling.before(scene)
    if(action==='down'&&scene.nextElementSibling)scene.nextElementSibling.after(scene)
    if(action==='removeClip'&&all('.scene').length>1)scene.remove()
    all('.scene').forEach((s,i)=>s.querySelector('b').textContent='Clip '+(i+1))
    changed();return
  }
  if(action==='schedule')return schedule(arg?[arg]:picks())
  if(action==='scheduleBack')return schedule(scheduleNames)
  if(action==='prepare')return prepare()
  if(action==='finalPlan')return finalPlan()
  if(action==='send'){
    const token=plan
    if(!token)throw Error('Review the schedule again.')
    close()
    show('Uploading to Buffer. Keep Cliploom open until verified.')
    try{
      const result=await api('send',{token,confirm:true})
      show(result.count+' scheduled posts verified in Buffer.')
    }finally{queue=null;await refresh();go('planner')}
    return
  }
  if(action==='queue'){queue=await api('queue');go('planner');return}
  if(action==='weekly'){
    if(picks().length<2||picks().some(n=>clip(n).p.clips.length!==6))throw Error('Choose at least two 24-second videos in order.')
    return modal(`<h2>Weekly compilation</h2><p>Make a private widescreen video from ${picks().length} Shorts, with side banners and chapters. One preview per Monday.</p><label>Week starting Monday<input id="week" type="date" value="${data.monday}"></label>${btn('buildWeek','Build video','primary wide')}`)
  }
  if(action==='buildWeek'){const week=$('week').value;close();return launch('weekly',{week,names:picks()})}
  if(['connect','unlock','link','lock','refreshAccounts','disconnect'].includes(action)){
    if(action==='disconnect'&&!confirm('Remove saved access for this channel? Schedules already in Buffer will stay there.'))return
    let params={}
    if(action==='connect'){params.secret=$('secret').value;$('secret').value=''}
    if(action==='unlock')params.unlock=true
    if(action==='link'){params.ids=checked('.destination');params.remember=$('remember').checked}
    if(action==='refreshAccounts')params.org=$('org').value
    queue=null
    data.connection=await api(({refreshAccounts:'choose',unlock:'connect'})[action]||action,params)
    go('accounts')
    if(['connect','unlock','refreshAccounts'].includes(action))$('targets')?.scrollIntoView({block:'start'})
    if(action==='link')show('Accounts saved. Choose a video in Library to schedule.')
    return
  }
}
document.addEventListener('click',async e=>{
  const el=e.target.closest('button[data-do]')
  if(!el||el.disabled)return
  if(uploading||busy){show('Please wait for the current step.');return}
  busy=true;el.setAttribute('aria-busy','true')
  try{await handle(el)}catch(err){show(err.message,true)}
  finally{busy=false;el.removeAttribute('aria-busy')}
})
document.addEventListener('change',async e=>{
  if(e.target.matches('.deliver'))flags()
  if(e.target.matches('.pick'))e.target.dataset.order=String(Date.now())
  if(e.target.id==='org'){
    try{await handle({dataset:{do:'refreshAccounts'}})}catch(err){show(err.message,true)}
  }
})
document.addEventListener('input',e=>{if(e.target.closest('#editform')&&!e.target.matches('video'))changed()})
window.addEventListener('beforeunload',e=>{if(dirty||uploading||busy){e.preventDefault();e.returnValue=true}})
$('dialog').addEventListener('cancel',()=>{plan=null})
async function start(){
  spaces=await request('spaces')
  if(!spaces.length||(spaces.length===1&&spaces[0].id==="legacy"&&!localStorage.getItem("cliploom.channel")))return intro()
  const last=localStorage.getItem('cliploom.channel')
  await openChannel(spaces.some(p=>p.id===last)?last:spaces[0].id)
}
start().catch(e=>show(e.message,true))
