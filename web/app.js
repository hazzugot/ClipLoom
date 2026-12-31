'use strict'
const $ = id => document.getElementById(id)
const nodes = s => [...document.querySelectorAll(s)]
const source = $('source')
let data, timer, dirty = false
const put = (parent, tag, text) => {
  const el = document.createElement(tag)
  el.textContent = text
  parent.append(el)
  return el
}
function showJob(job) {
  $('status').textContent = $('note').textContent = job.status
  $('sample').disabled = $('batch').disabled = $('analyse').disabled = $('render').disabled = $('preview').disabled = job.running
  clearTimeout(timer)
  if (job.running) timer = setTimeout(async () => {
    const next = await (await fetch('job')).json()
    if (next.running) showJob(next)
    else await refresh()
  }, 1800)
}
async function submit(body) {
  $('sample').disabled = $('batch').disabled = $('analyse').disabled = $('render').disabled = $('preview').disabled = true
  try {
    const result = await fetch('jobs', {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
    if (!result.ok) throw Error('Editor is busy. Refresh to check.')
    showJob(await result.json())
  } catch (e) { showJob({status:e.message}) }
}
function current() {
  const clips = nodes('.clip').map(row => {
    const get = cls => row.querySelector('.'+cls).value
    return {start:Number(get('start')), heading:get('heading'), text:get('text'), mode:get('mode'), focus:Number(get('focus'))}
  })
  return {id:$('slug').value, title:$('title').value, description:$('description').value, tags:$('tags').value.trim().split(/\s+/).map(t=>t.replace(/^#/,'')),
    episode:+$('episode').value, revision:+$('revision').value, width:+$('width').value, voice:$('voice').checked, clips}
}
function loadScript(p) {
  $('slug').value = p.id
  for(const k of ['title','description','episode','revision','width']) $(k).value=p[k]
  $('tags').value=p.tags.join(' ')
  $('voice').checked=p.voice && data.voice
  $('rows').replaceChildren()
  p.clips.forEach((clip,i)=>{
    const row=$('row').content.firstElementChild.cloneNode(true)
    const get=cls=>row.querySelector('.'+cls)
    row.querySelector('b').textContent='0'+(i+1)+'  /  0:'+String(i*4).padStart(2,'0')
    for(const k of Object.keys(clip))get(k).value=clip[k]
    get('jump').onclick=()=>{
      if(source.readyState){source.pause();source.currentTime=Number(get('start').value);$('cue').textContent='Clip '+(i+1)+' · source at '+get('start').value+' s'}
    }
    get('use').onclick=()=>{if(source.readyState){get('start').value=source.currentTime.toFixed(2);dirty=true}}
    $('rows').append(row)
  })
  dirty=false
}
function play(name,p,weekly) {
  $('watch').src=(weekly?'week/':'film/')+encodeURIComponent(name)
  $('watchtitle').textContent=p.title
  $('copy').textContent=name+'\n\n'+p.description+(weekly?'':'\n\n'+p.tags.map(t=>'#'+t).join(' '))
}
function updateReview() {
  $('cuts').replaceChildren()
  $('weeks').replaceChildren()
  if(!Object.keys(data.cuts).length)put($('cuts'),'p','Your first completed Short will appear here.')
  for(const [name,p] of Object.entries(data.cuts)){
    const row=put($('cuts'),'div','')
    const box=put(row,'input','')
    box.type='checkbox';box.value=name;box.setAttribute('aria-label','Include '+name)
    box.onchange=()=>{box.dataset.order=String(Date.now())}
    put(row,'button',name+' · '+p.title).onclick=()=>play(name,p,false)
    put(row,'button','Revise').onclick=()=>{
      if(dirty&&!confirm('Replace your current edits?'))return
      loadScript({...p,revision:p.revision+1})
      nodes('.tab')[0].click()
      $('cue').textContent='Reselect the original recording for this revision.'
      $('file').value='';changeFile()
    }
  }
  for(const [name,p] of Object.entries(data.editions))put($('weeks'),'button',name).onclick=()=>play(name,p,true)
  $('chart').replaceChildren()
  if(!data.views.length)put($('chart'),'p','No readings yet. Register your Shorts and run sync as described in docs/YOUTUBE.md.')
  const max=Math.max(1,...data.views.map(r=>r[1]||0))
  for(const [day,count,n] of data.views){
    put($('chart'),'p',day+' · '+n+' videos · '+(count==null?'unavailable':count.toLocaleString()+' views'))
    if(count!=null){const bar=put($('chart'),'meter','');bar.max=max;bar.value=count;bar.setAttribute('aria-label',day)}
  }
}
async function refresh() {
  const first=!data
  data=await (await fetch('data')).json()
  $('folder').textContent=data.inbox
  $('brand').textContent=data.brand.toUpperCase()+'   /   WORKSPACE'
  const chosen=$('file').value
  $('file').replaceChildren(new Option('Choose MP4…',''),...data.files.map(f=>new Option(f,f)))
  if(data.files.includes(chosen))$('file').value=chosen
  else source.removeAttribute('src')
  $('voice').disabled=!data.voice
  $('voiceHint').textContent=data.voice?'Caption timing follows George when enabled.':'Optional narration · see README for voice setup.'
  if(first){$('week').value=data.monday;loadScript(data.templates.mailbox)}
  updateReview()
  showJob(data.job)
}
function changeFile() {
  if($('file').value)source.src='in/'+encodeURIComponent($('file').value)
  else {source.removeAttribute('src');source.load()}
}
source.onloadedmetadata=()=>{$('cue').textContent=source.duration.toFixed(1)+' s · allow 4 seconds after each start.'}
source.onerror=()=>{$('cue').textContent='Cannot preview this recording. Try H.264 MP4.'}
$('file').onchange=changeFile
$('refresh').onclick=refresh
$('edit').oninput=e=>{if(!['template','file','source'].includes(e.target.id))dirty=true}
$('template').onchange=()=>{if(!dirty||confirm('Replace your edits with this starting script?'))loadScript(data.templates[$('template').value])}
$('render').onclick=()=>{
  const project=current()
  if(!$('file').value||!source.readyState)return showJob({status:'Choose a playable MP4 first.'})
  if(project.clips.some(c=>c.start<0||c.start+4>source.duration+0.01))return showJob({status:'Leave four seconds of footage after each start.'})
  submit({action:'render',project,file:$('file').value})
}
$('analyse').onclick=async()=>{
  if(!$('file').value) return showJob({status:'Choose a recording first.'})
  const selected=$('file').value
  showJob({status:'Looking for six active moments…'})
  $('sample').disabled=$('batch').disabled=$('analyse').disabled=$('render').disabled=$('preview').disabled=true
  try{
    const result=await fetch('jobs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'analyse',file:selected})})
    const payload=await result.json()
    if(!result.ok)throw Error(payload.status)
    if(selected!==$('file').value)throw Error('Recording changed. Analyse again.')
    nodes('.start').forEach((el,i)=>{el.value=payload.starts[i]})
    dirty=true
    showJob({status:'Six moments selected. Seek to check them, then render.'})
  }catch(e){showJob({status:e.message})}
}
$('sample').onclick=()=>submit({action:'sample',voice:$('voice').checked})
$('batch').onclick=()=>{
  const files=data.files.filter(f=>f.startsWith('mail-') && f.endsWith('.mp4'))
  if(!files.length)return showJob({status:'Add mail-*.mp4 recordings, then Refresh.'})
  if(confirm('Process '+files.length+' recording(s) at 1080p with automatic scripts? This ignores form edits, skips existing cuts and makes no posts.'))submit({action:'batch',voice:$('voice').checked})
}
$('preview').onclick=()=>{
  const names=nodes('#cuts input:checked').sort((a,b)=>a.dataset.order-b.dataset.order).map(e=>e.value)
  if(names.length<2)return showJob({status:'Check at least two Shorts.'})
  submit({action:'preview',week:$('week').value,names})
}
for(const tab of nodes('.tab'))tab.onclick=()=>{
  for(const el of nodes('section'))el.hidden=el.id!==tab.dataset.id
  for(const t of nodes('.tab'))t.classList.toggle('chosen',t===tab)
  source.pause();$('watch').pause();window.scrollTo(0,0)
}
refresh().catch(()=>{$('status').textContent='Connection lost. Restart the editor.'})
