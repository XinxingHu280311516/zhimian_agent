const $=s=>document.querySelector(s)
const view=$('#view'), modal=$('#modal'), dialog=$('dialog')
const paths={
 home:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 resume:'M14 2H5v20h14V7l-5-5v6h5M9 12h6M9 16h5',
 jd:'M3 7h18v14H3z M9 7V3h6v4M3 12q9 5 18 0M12 13v3',
 history:'M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v6l4 2',
 target:'M21 12a9 9 0 1 1-9-9M17 12a5 5 0 1 1-5-5M12 12l9-9M17 3v4h4',
 chat:'M5 4h14q2 0 2 2v10q0 2-2 2H9l-6 4V6q0-2 2-2M8 9h8M8 13h5',
 chart:'M4 20v-7M10 20V9M16 20V5M22 20V2',
 arrow:'M4 12h16m-7-7 7 7-7 7',next:'M9 5l7 7-7 7',
 upload:'M7 18H6A5 5 0 0 1 6 8a7 7 0 0 1 13 2 4 4 0 0 1-1 8h-1M12 21V10m-4 4 4-4 4 4',
 edit:'M12 4H5Q3 4 3 6v13q0 2 2 2h13q2 0 2-2v-7M9 15l1-4 9-9 3 3-9 9z',
 check:'M4 12l5 5L20 6', close:'M6 6l12 12M6 18 18 6',
 sparkle:'M10 3Q9 12 2 13q7 1 8 9 1-8 8-9-7-1-8-10M19 2v6m-3-3h6'
}
const icon=k=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const titles={home:'工作台',resume:'简历库',jd:'岗位库',history:'面试记录'}
const btn=(a,t,c='link',id='')=>`<button type="button" data-act="${a}" data-id="${esc(id)}" class="${c}">${t}</button>`
$('#features').innerHTML=['简历分析','多轮追问','即时评分'].map((x,i)=>`<span>${icon(['target','chat','chart'][i])}${x}</span>`).join('')
let user,token=localStorage.token,page='home',assets={resume:[],jd:[]},chosen={},sid,records=[],busy=false,timer
const label=x=>x.filename||x.content_text.trim().split('\n')[0].slice(0,38)
function notice(msg){
 if(dialog.open){
  modal.querySelector('.notice')?.remove()
  modal.insertAdjacentHTML('beforeend','<div class="notice">'+esc(msg)+'</div>')
  dialog.scrollTop=dialog.scrollHeight
 }else{
  clearTimeout(timer)
  $('#toast').textContent=msg
  $('#toast').hidden=false
  timer=setTimeout(()=>$('#toast').hidden=true,3700)
 }
}
async function api(path,data){
 const headers={}
 if(token) headers.Authorization='Bearer '+token
 let body=data
 if(data && !(data instanceof FormData)){
  headers['Content-Type']='application/json'
  body=JSON.stringify(data)
 }
 const res=await fetch('/api/'+path,{method:data?'POST':'GET',headers,body})
 const d=await res.json().catch(()=>({}))
 if(res.status===401){logout();auth()}
 if(!res.ok||d.error) throw Error(Array.isArray(d.detail)?'请检查输入的长度和格式':d.detail||d.error||'请求失败，请检查后端服务')
 return d
}
async function run(task,b){
 if(busy)return
 busy=true
 const old=b?.innerHTML
 if(b){b.disabled=true;b.textContent='处理中…'}
 try{await task()}catch(e){notice(e.message)}
 finally{busy=false;if(b){b.disabled=false;b.innerHTML=old}}
}
function popup(title,html){
 modal.innerHTML=`<div class="heading"><h2>${title}</h2><button data-act="close" aria-label="关闭">${icon('close')}</button></div>${html}`
 dialog.showModal()
 dialog.scrollTop=0
}
function auth(reg=false){
 popup(reg?'注册智面 AI':'登录智面 AI',`<form id="${reg?'register':'login'}">
 <label>用户名<input name="username" required minlength="2" maxlength="20" placeholder="2–20 个字符" autocomplete="username"></label>
 <label>密码<input name="password" required type="password" minlength="6" maxlength="30" placeholder="6–30 个字符" autocomplete="${reg?'new':'current'}-password"></label>
 <button class="primary">${reg?'注册':'登录'}</button>
 ${btn(reg?'login':'register',reg?'已有账号，去登录':'还没有账号？立即注册')}</form>`)
}
function logout(){
 token=user=sid=null
 localStorage.removeItem('token')
 sessionStorage.removeItem('session_id')
 chosen={};assets={resume:[],jd:[]};records=[]
 go('home')
}
async function init(){
 user=await api('me')
 records=JSON.parse(localStorage['sessions:'+user.id]||'[]')
 go('home')
 view.innerHTML='<div class="loading"></div>'
 try{
  await Promise.all(['jd','resume'].map(async k=>assets[k]=(await api(k+'/list')).items.flat()))
 }finally{go('home')}
 const last=sessionStorage.session_id
 if(last?.startsWith('u'+user.id+'-'))await restore(last)
}
function card(k){
 const r=k==='resume',x=chosen[k]
 return `<section class="card"><div class="row"><span class="badge">${icon(k)}</span><h3>${r?'个人简历':'目标岗位'}</h3>
 ${btn('pick','从'+titles[k]+'选择'+icon('next'),'link',k)}</div>
 <button class="drop" data-act="${x?'detail':'add'}" data-id="${k}" data-drop="${k}">
 ${icon(x?'check':r?'upload':'edit')}
 <strong>${x?esc(label(x)):r?'点击上传或拖拽简历至此':'输入岗位描述或上传截图'}</strong>
 <small>${x?(r?'查看简历与 AI 分析':'查看岗位详情'):r?'支持 PDF 格式，最大 10 MB':'支持文本粘贴、PNG / JPG 图片'}</small></button></section>`
}
function go(k){
 dialog.close()
 page=k
 $('#account').textContent=user?user.username:'登录 / 注册'
 $('nav').innerHTML=Object.keys(titles).map(a=>btn(a,icon(a)+titles[a],(k==='room'?'history':k)===a?'active':'')).join('')
 $('#hero').hidden=k!=='home'
 if(k==='room')return
 const n=Number(!!chosen.resume)+Number(!!chosen.jd)
 view.innerHTML=k==='home'?`<div class="heading"><h2>面试准备</h2><small>已准备 <em>${n} / 2</em>　<i class="${n?'on':''}"></i><i class="${n===2?'on':''}"></i></small></div>
 <div class="grid">${card('resume')+card('jd')}</div>
 ${btn('start',icon('sparkle')+'开始模拟面试'+icon('arrow'),'primary start')}`:
 `<div class="heading"><h2>${titles[k]}</h2>${k==='history'?btn('home','新建面试','outline'):btn('add',k==='resume'?'上传简历':'添加岗位','outline',k)}</div>${list(k)}`
}
function list(k){
 if(k==='history')return '<p>仅列出本浏览器记录的会话，内容可在服务端有效期内恢复。</p><div class="stack">'+(records.map(x=>btn('restore',esc(x.name)+'<small>'+esc(x.time)+'</small>','item',x.id)).join('')||'<div class="empty">暂无面试记录</div>')+'</div>'
 return '<div class="stack">'+(assets[k].map(x=>`<div class="item">${btn('detail',esc(label(x))+'<small>'+x.content_text.length+' 字 · 查看详情</small>','',k+':'+x.id)}${btn('choose','选择','outline',k+':'+x.id)}</div>`).join('')||'<p class="empty">暂无资料</p>')+btn('add',k==='resume'?'+ 上传简历':'+ 添加岗位','link',k)+'</div>'
}
function add(k){
 const r=k==='resume'
 popup(r?'上传简历':'添加目标岗位',`<form id="${k}">
 ${r?'':'<textarea name="content" placeholder="粘贴岗位描述（至少 10 个字符），或在下方选择截图"></textarea>'}
 <label>${r?'PDF 简历':'PNG / JPG 截图（优先识别图片）'} · 最大 10 MB
 <input type="file" name="file" accept="${r?'.pdf':'.jpg,.png'}" ${r?'required':''}></label>
 <button class="primary">保存并选择</button></form>`)
}
async function save(k,file,content=''){
 const form=new FormData(),r=k==='resume'
 if(file?.name){
  if(!file.size||file.size>10485760||!(r?/\.pdf$/i:/\.(jpg|png)$/i).test(file.name))throw Error('请检查文件格式和大小（不超过 10 MB）')
  form.append('file',file)
 }else if(!r&&content.trim().length>=10)form.append('content',content)
 else throw Error('请选择文件或输入至少 10 个字符')
 const d=await api(r?'resume/upload':'jd/save',form)
 const x={id:d.resume_id||d.jd_id,filename:d.filename,content_text:d.content||d.text_preview}
 assets[k].unshift(x)
 chosen[k]=x
 go('home')
 notice('已选择'+(r?'简历，可点击查看 AI 分析':'目标岗位'))
 if(r)assets.resume=(await api('resume/list')).items.flat()
 chosen[k]=assets[k].find(a=>a.id===x.id)||x
}
function detail(k,x){
 let s=x.summary_json
 if(typeof s==='string')try{s=JSON.parse(s)}catch{s=null}
 popup(k==='resume'?'简历详情':'岗位描述',`<div class="stack"><h3>${esc(label(x))}</h3>
 ${btn('choose','选择此'+(k==='resume'?'简历':'岗位'),'primary',k+':'+x.id)}
 ${k==='resume'?btn('analyze',s?'重新分析':'AI 简历分析','outline',x.id):''}
 ${s?`<h3>综合评分　<em>${esc(s.overall?.score)} / 100</em></h3><p>${esc(s.candidate_summary)}\n${esc(s.overall?.summary)}</p>
 ${(s.dimensions||[]).map(a=>`<details><summary>${esc(a.name)} · ${esc(a.score)} 分</summary><progress value="${Number(a.score)}" max="100"></progress><p>${esc(a.comment)}\n${esc([a.suggestions].flat().join('\n'))}</p></details>`).join('')}`:''}
 <details ${s?'':'open'}><summary>原文</summary><p>${esc(x.content_text)}</p></details></div>`)
}
function message(role,c,animate=false){
 if(role==='material')return
 const node=document.createElement('article')
 node.className=role==='user'?'user':''
 if(role==='evaluation'){
  node.innerHTML=`<em>AI 点评 · ${esc(c.score)} 分</em><p>${esc(c.evaluation)}</p><details><summary>参考答案</summary><p>${esc(c.reference_answer)}</p></details>`
 }else{
  node.innerHTML='<em>'+(role==='user'?'我的回答':'AI 面试官')+'</em><p></p>'
  const p=node.querySelector('p')
  if(animate&&!reduced.matches){
   let i=0
   const t=setInterval(()=>{
    p.textContent=c.slice(0,i+=2)
    if(i>=c.length||!node.isConnected)clearInterval(t)
   },24)
  }else p.textContent=c
 }
 $('#messages').append(node)
}
function room(id,messages,done){
 go('room')
 sid=sessionStorage.session_id=id
 view.innerHTML=`<div class="heading"><h2>模拟面试</h2>${btn('home','返回工作台','outline')}</div>
 <div class="stack" id="messages"></div><div id="answer"></div>`
 for(const m of messages)message(m.role,m.content,messages.length===1)
 answer(done)
}
function answer(done){
 const count=$$('#messages .user').length
 $('#answer').innerHTML=done?'<p>面试已结束，共完成 '+count+' 轮回答。</p>'+btn('home','再练一次','primary'):
 `<form id="chat"><p>第 ${count+1} 轮</p><textarea required minlength="2" name="reply" placeholder="输入你的回答，Ctrl + Enter 提交"></textarea><button class="primary">提交回答</button></form>`
 window.scrollTo(0,document.body.scrollHeight)
}
const $$=s=>document.querySelectorAll(s)
async function restore(id){
 const d=await api('interview/history?session_id='+encodeURIComponent(id))
 if(!d.messages.length){
  if(sessionStorage.session_id===id)sessionStorage.removeItem('session_id')
  throw Error('会话已过期，请重新开始')
 }
 room(id,d.messages,d.round>=d.max_rounds||d.messages.at(-1).role==='evaluation')
}
async function start(){
 for(const k of ['resume','jd'])if(!chosen[k])return popup('请选择'+titles[k].slice(0,2),list(k))
 const d=await api('interview/start',{resume_id:chosen.resume.id,jd_id:chosen.jd.id})
 room(d.session_id,[{role:'interviewer',content:d.question}],false)
 records.unshift({id:sid,time:new Date().toLocaleString(),name:label(chosen.jd)})
 localStorage['sessions:'+user.id]=JSON.stringify(records)
}
document.addEventListener('submit',e=>{
 e.preventDefault()
 const f=e.target,data=new FormData(f),k=f.id
 run(async()=>{
  if(k==='chat'){
   const input=data.get('reply').trim()
   if(input.length<2)throw Error('请至少输入两个字符')
   f.querySelector('textarea').readOnly=true
   let d
   try{d=await api('interview/chat',{session_id:sid,user_input:input})}
   finally{f.querySelector('textarea').readOnly=false}
   message('user',input)
   message('evaluation',d)
   if(!d.finished)message('interviewer',d.next_question,true)
   answer(d.finished)
  }else if(k==='login'||k==='register'){
   const d=await api(k,Object.fromEntries(data))
   if(k==='register'){auth();modal.querySelector('input').value=data.get('username');return notice('注册成功，请登录')}
   localStorage.token=token=d.token
   await init()
  }else await save(k,data.get('file'),data.get('content')||'')
 },e.submitter)
})
document.addEventListener('keydown',e=>{
 if(e.ctrlKey&&e.key==='Enter'&&e.target.name==='reply')e.target.form.requestSubmit(e.target.form.querySelector('button'))
})
dialog.oncancel=e=>{if(busy)e.preventDefault()}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-act]')
 if(!b||busy)return
 const {act:a,id}=b.dataset
 if(a==='close')return dialog.close()
 if(a==='home')return go(a)
 if(a==='register'||a==='login'||!user)return auth(a==='register')
 if(a==='account')return popup(esc(user.username),btn('logout','退出登录','outline'))
 if(a==='logout')return logout()
 if(a in titles)return go(a)
 if(a==='add')return add(id)
 if(a==='pick')return popup(titles[id],list(id))
 const [k,num]=id.split(':')
 const x=num?assets[k].find(v=>v.id===Number(num)):chosen[k]
 if(a==='choose'){chosen[k]=x;return go('home')}
 if(a==='detail')return detail(k,x)
 if(a==='analyze')return run(async()=>{
  const r=assets.resume.find(v=>v.id===Number(id))
  r.summary_json=(await api('resume/summary',{resume_id:r.id})).summary
  detail('resume',r)
 },b)
 if(a==='start')return run(start,b)
 if(a==='restore')return run(()=>restore(id),b)
})
for(const type of ['dragover','dragleave','drop'])document.addEventListener(type,e=>{
 e.preventDefault()
 const b=e.target.closest('[data-drop]')
 if(!b||busy)return
 b.classList.toggle('drag',type==='dragover')
 if(type==='drop')user?run(()=>save(b.dataset.drop,e.dataTransfer.files[0]),b):auth()
})
document.addEventListener('pointermove',e=>{
 const b=e.target.closest('.start')
 if(!b||reduced.matches)return
 const r=b.getBoundingClientRect()
 b.style.translate=(e.clientX-r.left-r.width/2)*.055+'px '+(e.clientY-r.top-r.height/2)*.14+'px'
 b.onpointerleave=()=>b.style.translate=''
})
window.addEventListener('storage',e=>{if(e.key==='token')location.reload()})
async function health(){
 const ok=await fetch('/health').then(r=>r.json()).then(d=>d.status==='ok').catch(()=>false)
 $('#status').textContent=ok?'服务在线':'服务离线'
 $('#status').style.setProperty('--dot',ok?'#4bf5af':'#ff9361')
}
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
health()
go('home')
if(token)run(init)

// Project a twisted ring of luminous filaments onto the hero canvas.
function artwork(){
 const canvas=$('canvas'),ctx=canvas.getContext('2d')
 const {sin,cos,PI}=Math
 let last=-100,dx=0,dy=0
 const stars=Array.from({length:340},()=>[Math.random(),Math.random(),Math.random()])
 window.addEventListener('pointermove',e=>{
  dx=e.clientX/innerWidth-.5
  dy=e.clientY/innerHeight-.5
 })
 function draw(now){
  if(!reduced.matches)requestAnimationFrame(draw)
  if(now-last<45||$('#hero').hidden)return
  last=now
  const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(devicePixelRatio,2)
  if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){
   canvas.width=Math.round(w*d);canvas.height=Math.round(h*d)
  }
  ctx.setTransform(d,0,0,d,0,0)
  ctx.clearRect(0,0,w,h)
  const t=now*.00024,s=Math.min(h/375,w/600),mobile=innerWidth<=760
  ctx.save()
  ctx.translate(w*(mobile ? .64 : .56)+dx*13,h*.5+dy*10)
  ctx.scale(s,s)
  const glow=ctx.createRadialGradient(0,0,20,0,0,300)
  glow.addColorStop(0,'#086c9d50');glow.addColorStop(1,'#0756ae00')
  ctx.fillStyle=glow;ctx.fillRect(-320,-220,640,440)
  for(const [x,y,z] of stars){
   ctx.fillStyle='rgba(90,210,255,'+(z*.68)+')'
   ctx.fillRect(x*850-425,y*340-170+sin(t+x*60)*7,z*2,z*2)
  }
  ctx.rotate(-.29+.04*sin(t))
  ctx.lineWidth=.7
  for(let i=0;i<4;i++){
   ctx.strokeStyle='#5ad6ff38'
   ctx.setLineDash(i%2?[2,7]:[])
   ctx.beginPath()
   ctx.ellipse(0,0,250+i*28,116+i*9,i*.16,0,2*PI)
   ctx.stroke()
  }
  ctx.setLineDash([])
  const grad=ctx.createLinearGradient(-190,-60,185,80)
  grad.addColorStop(0,'#2285ff');grad.addColorStop(.36,'#24ccff');grad.addColorStop(.68,'#41ffe0');grad.addColorStop(1,'#447aff')
  ctx.globalCompositeOperation='lighter'
  ctx.strokeStyle=ctx.fillStyle=grad
  for(let j=0;j<118;j++){
   const b=j/118*2*PI
   ctx.beginPath()
   for(let i=0;i<=320;i++){
    const a=i*PI/160,u=b+2*a+t
    const radius=166+44*cos(u)+15*sin(a*3+t)+10*sin(2*u)
    const x=radius*cos(a)
    const y=radius*sin(a)*.49+42*sin(u)+21*cos(2*a+t)+9*sin(3*a-t)
    ctx.lineTo(x,y)
    if(i%3===0 && j%2===0){
     ctx.globalAlpha=.52+.36*cos(b*4+t)
     ctx.fillRect(x,y,1.5,1.5)
    }
   }
   ctx.globalAlpha=.13+.09*sin(b*5)
   ctx.stroke()
  }
  ctx.restore()
 }
 draw(0)
 window.addEventListener('resize',()=>{last=-100;drawOnce()})
 function drawOnce(){if(reduced.matches)draw(0)}
 reduced.addEventListener('change',()=>{last=-100;draw(0)})
}
artwork()

