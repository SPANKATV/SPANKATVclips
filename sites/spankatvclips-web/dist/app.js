const $=id=>document.getElementById(id);let seconds=null,filter='review';let clips=JSON.parse(localStorage.getItem('spanka-clips')||'[]').filter(c=>c.state!=='rejected'||c.post?.remote_id);localStorage.setItem('spanka-clips',JSON.stringify(clips));
function toast(text){$('toast').textContent=text;$('toast').hidden=false;setTimeout(()=>$('toast').hidden=true,6500)}
function tab(name){document.querySelectorAll('.tab').forEach(e=>e.hidden=e.id!==name);document.querySelectorAll('[data-tab]').forEach(e=>e.classList.toggle('active',e.dataset.tab===name));$('breadcrumb').textContent=name==='clips'?'Meus clipes':'Estúdio';render()}
document.querySelectorAll('[data-tab]').forEach(e=>e.onclick=()=>tab(e.dataset.tab));
document.querySelectorAll('[data-seconds]').forEach(e=>e.onclick=()=>{seconds=Number(e.dataset.seconds);document.querySelectorAll('[data-seconds]').forEach(b=>b.classList.toggle('selected',b===e))});
function save(){localStorage.setItem('spanka-clips',JSON.stringify(clips));render()}
function slug(value){try{const u=new URL(value);if(u.protocol!=='https:')return null;if(u.hostname==='clips.twitch.tv')return /^[\w-]+$/.test(u.pathname.slice(1))?u.pathname.slice(1):null;if(['www.twitch.tv','twitch.tv'].includes(u.hostname)){const m=u.pathname.match(/^\/[\w]+\/clip\/([\w-]+)$/);return m?.[1]}return null}catch{return null}}
function render(){ $('count').textContent=clips.filter(c=>c.state==='review').length;const list=$('clipList');list.replaceChildren();const visible=clips.filter(c=>c.state===filter);if(!visible.length){const e=document.createElement('div');e.className='empty-list';e.textContent='Nenhum clipe nesta seleção. Gere um na Twitch e adicione o link para revisar.';list.append(e)}for(const c of visible){const card=document.createElement('article');card.className='clip-card';const iframe=document.createElement('iframe');iframe.src=`https://clips.twitch.tv/embed?clip=${encodeURIComponent(c.slug)}&parent=${encodeURIComponent(location.hostname)}&autoplay=false`;iframe.title=c.title;iframe.allowFullscreen=true;card.append(iframe);const input=document.createElement('input');input.value=c.title;input.setAttribute('aria-label','Título do clipe');input.onchange=()=>{c.title=input.value;c.titleEdited=true;save()};card.append(input);const actions=document.createElement('div');actions.className='actions';for(const [label,state] of [['Aprovar','approved'],['Reprovar','rejected'],['Voltar à revisão','review']]){if(c.state===state)continue;const b=document.createElement('button');b.className=state==='approved'?'primary':'secondary';b.textContent=label;b.onclick=()=>{c.state=state;save()};actions.append(b)}const a=document.createElement('a');a.href=c.url;a.target='_blank';a.rel='noopener';a.textContent='Abrir na Twitch ↗';actions.append(a);card.append(actions);list.append(card)}}
$('addClip').onclick=()=>{const value=$('clipUrl').value.trim(),id=slug(value);if(!id)return toast('Cole um link válido de clipe da Twitch.');if(clips.some(c=>c.slug===id))return toast('Esse clipe já está na sua lista.');clips.unshift({slug:id,url:value,title:'Meu momento da live',state:'review'});$('clipUrl').value='';save();tab('clips')};
document.querySelectorAll('[data-filter]').forEach(e=>e.onclick=()=>{filter=e.dataset.filter;document.querySelectorAll('[data-filter]').forEach(b=>b.classList.toggle('active',b===e));render()});
$('create').onclick=()=>{const channel=$('channel').value.trim();if(!/^\w{1,25}$/.test(channel))return toast('Confira o nome do canal Twitch.');window.open(`https://www.twitch.tv/${encodeURIComponent(channel)}/clip`,'_blank','noopener');toast(`Editor nativo aberto. Ajuste para ${seconds}s, finalize na Twitch e adicione o link aqui. Não há gravação no PC.`)};
for(const id of ['settingsBtn','connectTop'])$(id).onclick=()=>{$('redirect').textContent=location.origin+'/';$('settings').showModal()};
$('authorize').onclick=()=>toast('Conexão automática ainda em implementação. Por enquanto use o editor nativo da Twitch; nenhuma conta foi conectada.');$('disconnect').onclick=()=>toast('Não há autorização Twitch salva neste site.');
let awaitingClipDurationUntil=0;
function command(text){
 let n=text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
 n=n.replace(/\bchat\s+e\s*p\s*3\b/g,'gpt');
 n=n.replace(/\bchat\s*(?:chepete|rept|ipt|g[ .,]*p[ .,]*t|gpt)\b/g,'gpt').replace(/\bminutus?\b/g,'minutos').replace(/\b(?:segundus?|segunds?|segun)\b/g,'segundos');
 n=n.replace(/\b(?:chat\s+)?(?:chepete|gepete|jepe te|jepete|g p t|g pt|ge pe te|rept|ipt)\b/g,'gpt').replace(/\b(?:clipe|clipa|clipei|clipa ai|clipe ai)\b/g,'clip');
 if(handleTimerCommand(n))return;
 if(/\b(nao|nunca)\b/.test(n))return;
 const wake=/\b(?:g\s*p\s*t|chepete)\b/.test(n);
 if(!wake&&Date.now()>awaitingClipDurationUntil)return;
 if(wake)awaitingClipDurationUntil=Date.now()+12000;
 const words={um:1,uma:1,dois:2,duas:2,tres:3,quatro:4,cinco:5,seis:6,sete:7,oito:8,nove:9,dez:10,onze:11,doze:12,quinze:15,vinte:20,trinta:30,quarenta:40,cinquenta:50,sessenta:60};
 n=n.replace(/\b(um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|quinze|vinte|trinta|quarenta|cinquenta|sessenta)\b/g,w=>String(words[w]));
 n=n.replace(/(\d+) e (\d+)/g,(_,a,b)=>String(Number(a)+Number(b)));
 const parts=[...n.matchAll(/(\d+(?:[.,]\d+)?)\s*(segundos?|minutos?|seg\b|min\b)/g)];
 if(!parts.length)return toast('Comando recebido. Diga quantos segundos ou minutos.');
 const duration=parts.reduce((sum,m)=>sum+Number(m[1].replace(',','.'))*(m[2].startsWith('min')?60:1),0);
 if(duration<5||duration>3600)return toast('Você pediu '+duration+' segundos. O editor aceita entre 5 segundos e uma hora por pedido; seu tempo não foi alterado.');
 awaitingClipDurationUntil=0;seconds=duration;routeClip(duration);
}
function manualCut(){const duration=Number($('command').value);if(!$('command').value.trim()||!Number.isInteger(duration)||duration<5||duration>3600)return toast('Informe de 5 a 3600 segundos.');seconds=duration;routeClip(duration)}
$('command').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();manualCut()}};
let recognition,voiceRetry,voiceBlocked=false,speechStartedAt=null;
function startListening(){
 return; // Manual clip buttons only; no microphone access. 
 const API=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!API){$('voiceState').textContent='Este navegador não oferece reconhecimento de voz. Abra em um navegador compatível.';return}
 if(recognition||voiceBlocked)return;
 const current=new API();recognition=current;current.lang='pt-BR';current.continuous=true;
 current.onspeechstart=()=>{speechStartedAt=Date.now()};
 current.onstart=()=>{$('voiceState').textContent='Ouvindo. Diga: Clip ChatGPT, seguido do tempo que você quer.'};
 current.onresult=e=>{for(let i=e.resultIndex;i<e.results.length;i++)if(e.results[i].isFinal){command(e.results[i][0].transcript);speechStartedAt=null}};
 current.onerror=e=>{if(['not-allowed','service-not-allowed','audio-capture'].includes(e.error)){voiceBlocked=true;$('voiceState').textContent=e.error==='audio-capture'?'Microfone não encontrado. Conecte seu microfone.':'Permita o microfone nas configurações deste site para iniciar a escuta.'}};
 current.onend=()=>{recognition=null;if(!voiceBlocked)voiceRetry=setTimeout(startListening,1500)};
 try{current.start()}catch{recognition=null;voiceRetry=setTimeout(startListening,2000)}
}
$('export').onclick=()=>{const blob=new Blob([JSON.stringify(clips.filter(c=>c.state==='approved'),null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='spankatv-clipes-aprovados.json';a.click();URL.revokeObjectURL(a.href)};render();

// Official Twitch connection and persistent asynchronous capture queue.
const connectionKey='spanka-twitch-client';
localStorage.setItem(connectionKey,'e1v07cx79mkfn1vkgp858uo2xus4zg');
$('clientId').value=localStorage.getItem(connectionKey)||'';
let twitchToken=sessionStorage.getItem('spanka-twitch-token')||'';
const callback=new URLSearchParams(location.hash.slice(1));
if(callback.has('access_token')){
 const expected=sessionStorage.getItem('spanka-oauth-state');
 if(expected && callback.get('state')===expected){twitchToken=callback.get('access_token');sessionStorage.setItem('spanka-twitch-token',twitchToken);sessionStorage.removeItem('spanka-oauth-state')}
 else toast('A resposta de conexão não corresponde ao pedido. Conecte novamente.');
 history.replaceState(null,'',location.pathname+location.search);
}
function connectionState(){$('connectionLabel').textContent=twitchToken?'Twitch conectada':'Conectar Twitch'}
connectionState();
$('authorize').onclick=()=>{
 const client=$('clientId').value.trim();if(!/^[a-zA-Z0-9]+$/.test(client)){$('developerSetup').open=true;return toast('Falta cadastrar o SPANKATVclips na Twitch uma única vez. Depois será só clicar em Entrar com a Twitch e Autorizar.');}
 localStorage.setItem(connectionKey,client);
 const state=crypto.randomUUID();sessionStorage.setItem('spanka-oauth-state',state);
 const params=new URLSearchParams({client_id:client,redirect_uri:location.origin+'/',response_type:'token',scope:'clips:edit',state});
 location.assign('https://id.twitch.tv/oauth2/authorize?'+params);
};
$('disconnect').onclick=()=>{sessionStorage.removeItem('spanka-twitch-token');twitchToken='';connectionState();toast('Conexão removida deste navegador. Seus clipes continuam na lista.')};
async function helix(path,method='GET'){
 if(!twitchToken)throw Error('Conecte a Twitch uma vez para criar clipes automaticamente.');
 const response=await fetch('https://api.twitch.tv/helix/'+path,{method,headers:{Authorization:'Bearer '+twitchToken,'Client-Id':localStorage.getItem(connectionKey)||''}});
 const data=await response.json();if(!response.ok){if(response.status===401){twitchToken='';sessionStorage.removeItem('spanka-twitch-token');connectionState()}throw Error(data.message||'A Twitch recusou o pedido ('+response.status+').')}
 return data;
}
let capturing=false;
async function createNativeClip(duration){
 seconds=duration;
 if(capturing)return toast('O pedido anterior ainda está sendo enviado.');
 const channel=$('channel').value.trim();if(!/^\w{1,25}$/.test(channel))return toast('Confira o nome do canal Twitch.');
 if(!twitchToken){$('settings').showModal();$('redirect').textContent=location.origin+'/';return toast('Falta conectar a Twitch para o clipe chegar direto à lista.')}
 capturing=true;$('create').disabled=true;sendTimerOverlay('clip_pending');
 try{
 const user=(await helix('users?login='+encodeURIComponent(channel))).data?.[0];if(!user)throw Error('Canal não encontrado.');
 const stream=(await helix('streams?user_id='+user.id)).data?.[0];if(!stream)throw Error('Este canal está offline.');
 const result=(await helix('clips?'+new URLSearchParams({broadcaster_id:user.id,duration:String(seconds)}),'POST')).data?.[0];if(!result?.id)throw Error('A Twitch não retornou o identificador do clipe.');
 clips.unshift({slug:result.id,url:'https://clips.twitch.tv/'+result.id,title:'Novo clipe de '+channel,state:'review',captureState:'processing',editUrl:result.edit_url,createdAt:Date.now()});save();tab('clips');toast('Clipe solicitado. Ele aparecerá nesta fila assim que a Twitch terminar.');
 pollPending();
 }catch(error){toast(error.message);sendTimerOverlay('clip_failed')}finally{capturing=false;$('create').disabled=false}
}
let polling=false;
async function pollPending(){
 if(polling||!twitchToken)return;polling=true;
 try{for(const c of clips.filter(c=>c.captureState==='processing')){
  try{const result=(await helix('clips?id='+encodeURIComponent(c.slug))).data?.[0];
   if(result){c.captureState='ready';c.url=result.url;c.title=result.title||c.title;c.duration=result.duration;save();sendTimerOverlay('clip_ready')}
   else if(Date.now()-c.createdAt>65000){c.captureState='failed';c.error='A Twitch não concluiu este clipe. Tente novamente durante a live.';save();sendTimerOverlay('clip_failed')}
  }catch(error){c.error=error.message;save();break}
 }}finally{polling=false}
}
setInterval(pollPending,5000);pollPending();
const originalRender=render;
render=function(){originalRender();const visible=clips.filter(c=>c.state===filter);[...$('clipList').querySelectorAll('.clip-card')].forEach((card,i)=>{
 const c=visible[i],note=document.createElement('p');note.className='micro';
 note.textContent=c.captureState==='processing'?'Preparando na Twitch…':c.captureState==='failed'?c.error:'Salvo para você assistir depois. Nenhum envio ao YouTube foi realizado.';
 card.prepend(note);if(c.captureState==='processing'||c.captureState==='failed'){card.querySelector('iframe')?.remove()}
 if(c.editUrl){const edit=document.createElement('a');edit.href=c.editUrl;edit.target='_blank';edit.rel='noopener';edit.textContent='Ajustar trecho na Twitch ↗';card.append(edit)}
});};

render();

// Start on load and recover after the browser's first user gesture, if required.
if(!new URLSearchParams(location.search).has('desktop'))startListening();
document.addEventListener('pointerdown',()=>{if(!recognition&&!new URLSearchParams(location.search).has('desktop')){voiceBlocked=false;clearTimeout(voiceRetry);startListening()}},{once:true});

// Gameplay stopwatch: speech commands do not create or upload clips.
let timerElapsed=0,timerStarted=null,timerAliases={grava:'start',rec:'start',timer:'start',time:'start',taimer:'start',pause:'pause',pausa:'pause',pausou:'pause',parou:'pause','para de grava':'pause','para de gravar':'pause',stop:'pause',play:'start',deleta:'delete',delete:'delete'};
function drawTimer(){
 const total=Math.floor((timerElapsed+(timerStarted===null?0:performance.now()-timerStarted))/1000);
 const h=Math.floor(total/3600),m=Math.floor(total/60)%60,sec=total%60;
 $('timerDisplay').textContent=(h?String(h).padStart(2,'0')+':':'')+String(m).padStart(2,'0')+':'+String(sec).padStart(2,'0');
 $('timerStatus').textContent=timerStarted===null?'Pausado':'Contando';
}
function handleTimerCommand(text){
 if(/\d/.test(text))return false;
 const n=text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z ]/g,' ').trim().replace(/\s+/g,' ');
 const action=timerAliases[n];if(!action)return false;
 sendTimerOverlay(action);
 if(action==='delete'){timerElapsed=0;timerStarted=null;$('gameTimer').hidden=true}
 else if(action==='pause'){if(timerStarted!==null){timerElapsed+=performance.now()-timerStarted;timerStarted=null}}
 else{$('gameTimer').hidden=false;if(timerStarted===null)timerStarted=performance.now()}
 drawTimer();return true;
}
setInterval(drawTimer,250);

async function queueGameplay(duration){
 const id='vod-'+crypto.randomUUID(),now=speechStartedAt||Date.now();
 const request={slug:id,url:'',title:'Gameplay · '+duration+' segundos',state:'review',captureState:'locating_vod',createdAt:now,requestedSeconds:duration,kind:'gameplay',channel:$('channel').value.trim()};
 clips.unshift(request);save();tab('clips');
 try{
 const user=(await helix('users?login='+encodeURIComponent(request.channel))).data?.[0];if(!user)throw Error('Canal não encontrado.');
 const stream=(await helix('streams?user_id='+user.id)).data?.[0];if(!stream)throw Error('Canal offline. Não foi possível marcar o instante da gameplay ao vivo.');
 const end=(now-Date.parse(stream.started_at))/1000-1.5,start=end-duration;
 if(start<0)throw Error('O tempo pedido é maior que o tempo disponível nesta transmissão.');
 request.streamId=stream.id;request.start=start;request.end=end;
 const videos=(await helix('videos?user_id='+user.id+'&type=archive&first=5')).data||[];
 const vod=videos.find(v=>v.stream_id===stream.id);
 if(!vod){request.captureState='waiting_vod';request.error='Trecho marcado. Aguardando o VOD desta transmissão ficar disponível.'}
 else{request.vodUrl=vod.url;request.captureState='awaiting_editor';request.error='VOD e intervalo localizados. Falta conectar o editor do Creator para renderizar a prévia.'}
 }catch(error){request.captureState='failed';request.error=error.message}
 save();
}
const previousRender=render;
render=function(){previousRender();const visible=clips.filter(c=>c.state===filter);[...$('clipList').querySelectorAll('.clip-card')].forEach((card,i)=>{
 const c=visible[i];if(c.kind!=='gameplay')return;
 card.querySelector('iframe')?.remove();
 card.querySelectorAll('a').forEach(a=>a.remove());
 const note=document.createElement('p');note.className='micro';note.textContent=c.error||'Localizando VOD e intervalo da gameplay…';card.prepend(note);
 if(c.vodUrl){const a=document.createElement('a');a.href=c.vodUrl;a.target='_blank';a.rel='noopener';a.textContent='Abrir VOD original ↗';card.append(a)}
});};render();

let monitorBusy=false;
async function monitorLive(){
 if(monitorBusy)return;monitorBusy=true;
 try{
  if(!twitchToken){$('liveStatus').textContent='Conecte sua Twitch uma vez para acompanhar a live automaticamente.';return}
  const channel=$('channel').value.trim();if(!/^\w{1,25}$/.test(channel))return;
  const user=(await helix('users?login='+encodeURIComponent(channel))).data?.[0];if(!user)throw Error('Canal não encontrado.');
  const live=(await helix('streams?user_id='+user.id)).data?.[0];
  $('liveStatus').textContent=live?'● AO VIVO · '+channel+' · aguardando seu comando':'○ OFFLINE · aguardando a próxima live de '+channel;
  const beforePending=JSON.stringify(clips);
  const pending=clips.filter(c=>c.kind==='gameplay'&&c.captureState==='waiting_vod');
  if(pending.length){
   const videos=(await helix('videos?user_id='+user.id+'&type=archive&first=20')).data||[];
   for(const c of pending.filter(c=>c.channel===channel)){const vod=videos.find(v=>v.stream_id===c.streamId);if(vod){c.vodUrl=vod.url;c.captureState='awaiting_editor';c.error='VOD localizado. Editor do Creator ainda precisa ser conectado para gerar a prévia.'}}
   if(JSON.stringify(clips)!==beforePending)save();
  }
 }catch(error){$('liveStatus').textContent=error.message}finally{monitorBusy=false}
}
setInterval(monitorLive,30000);monitorLive();

let editorToken='',editorBusy=false;
async function syncEditor(){
 if(editorBusy)return;editorBusy=true;const beforeSync=JSON.stringify(clips);
 try{
 if(!editorToken){const health=await fetch('/api/engine',{cache:'no-store'});if(!health.ok)return;editorToken=(await health.json()).token;if(!editorToken)return}
 for(const c of clips.filter(c=>c.kind==='gameplay'&&c.captureState==='awaiting_editor')){
  const r=await fetch('/api/gameplay',{method:'POST',headers:{'Content-Type':'application/json','X-Spanka-Token':editorToken},body:JSON.stringify({slug:c.slug,vodUrl:c.vodUrl,start:c.start,end:c.end})});
  const data=await r.json();if(!r.ok){c.error=data.error;continue}c.editorId=data.id;c.captureState='editing';c.error='Trecho na fila do editor Creator. A prévia aparecerá aqui.';save();
 }
 const response=await fetch('/api/jobs',{headers:{'X-Spanka-Token':editorToken},cache:'no-store'});if(!response.ok){if([401,403].includes(response.status))editorToken='';return}
 const serverJobs=await response.json();const activeJobIds=new Set(serverJobs.filter(j=>!j.deleted).map(j=>j.id));clips=clips.filter(c=>!c.editorId||activeJobIds.has(c.editorId));
 for(const job of serverJobs){
  if(job.deleted)continue;
  let c=clips.find(c=>c.slug===job.requestId);if(!c&&job.requestId){c={slug:job.requestId,url:'',kind:'gameplay',editorId:job.id,title:job.title||'Gameplay em preparação',state:'review',captureState:'editing',createdAt:Date.now()};clips.unshift(c)}if(!c)continue;
  c.hasPreview=job.hasPreview;c.editorId=job.id;c.vodUrl=job.vodUrl||c.vodUrl;c.start=job.start??c.start;c.end=job.end??c.end;
  c.creatorId=job.creatorId;c.description=job.description;c.post=job.post;if(job.post?.state==='uploaded')c.state='sent';c.creatorState=job.creatorState;if(job.creatorState==='rejected')c.state='rejected';c.titleOptions=job.titleOptions;
  if(!c.titleEdited&&job.title)c.title=job.title;
  if(job.state==='ready'){c.captureState='ready';c.previewUrl='/api/preview/'+job.id+'?revision='+encodeURIComponent(job.revision||0);c.error=job.message||'Corte pronto. Assista antes de aprovar.';c.creatorId=job.creatorId}
  else if(['error','interrompido'].includes(job.state)){c.captureState='failed';c.error=job.message}
  else{c.captureState='editing';c.error=job.message||'Na fila…'}
 }
 if(JSON.stringify(clips)!==beforeSync)save();
 }catch{/* Static hosting has no rendering engine; do not claim it is connected. */}finally{editorBusy=false}
}
const renderWithoutVideo=render;
render=function(){renderWithoutVideo();const visible=clips.filter(c=>c.state===filter);[...$('clipList').querySelectorAll('.clip-card')].forEach((card,i)=>{
 const c=visible[i];if(c.kind==='gameplay'&&c.previewUrl){const v=document.createElement('video');v.src=c.previewUrl;v.controls=true;v.preload='metadata';v.style.width='100%';card.prepend(v)}
});};
setInterval(syncEditor,5000);syncEditor();

async function sendTimerOverlay(action){
 try{if(!editorToken){const r=await fetch('/api/engine',{cache:'no-store'});editorToken=(await r.json()).token}
 const response=await fetch('/api/timer',{method:'POST',headers:{'Content-Type':'application/json','X-Spanka-Token':editorToken},body:JSON.stringify({action})});
 if(!response.ok)toast('O contador está no aplicativo, mas a janela flutuante precisa do motor atualizado.');
 }catch{toast('Motor do contador flutuante indisponível.');}
}

$('updateApp').onclick=async()=>{
 if(!window.pywebview?.api?.update)return toast('O botão Atualizar instala versões no aplicativo desktop.');
 $('updateApp').disabled=true;toast('Conferindo atualizações no GitHub…');
 try{toast((await window.pywebview.api.update()).message)}catch{toast('Falha na atualização. Sua fila e conexão foram preservadas.')}finally{$('updateApp').disabled=false}
};
let voiceCursor=0,nativeVoicePolling=false;
async function desktopSession(){
 try{
  const h=await fetch('/api/engine',{cache:'no-store'});const health=await h.json();editorToken=health.token;timerAliases=health.timerCommands||{};
  const headers={'X-Spanka-Token':editorToken};
  if(twitchToken){await fetch('/api/session',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({token:twitchToken})})}
  else{const r=await fetch('/api/session',{headers,cache:'no-store'});const session=await r.json();if(session.token){twitchToken=session.token;sessionStorage.setItem('spanka-twitch-token',twitchToken);connectionState();monitorLive()}}
  if(health.nativeVoice){
   voiceCursor=health.voiceCursor||0;
   voiceBlocked=true;recognition?.stop();clearTimeout(voiceRetry);
   const poll=async()=>{if(nativeVoicePolling)return;nativeVoicePolling=true;try{const r=await fetch('/api/voice?after='+voiceCursor,{headers,cache:'no-store'});const data=await r.json();$('voiceState').textContent=data.status;for(const e of data.events){voiceCursor=e.id;speechStartedAt=e.timestamp;if(!e.timerHandled)command(e.text);speechStartedAt=null}}catch{}finally{nativeVoicePolling=false}};
   setInterval(poll,1000);poll();
  }
 }catch{}
}
desktopSession();
const disconnectSession=$('disconnect').onclick;
$('disconnect').onclick=async()=>{disconnectSession();if(editorToken)await fetch('/api/session',{method:'POST',headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},body:'{"token":""}'})};

async function editorRequest(method='GET',body){
 if(!editorToken){const r=await fetch('/api/engine',{cache:'no-store'});editorToken=(await r.json()).token}
 const r=await fetch('/api/editor',{method,headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});const result=await r.json();if(!r.ok)throw Error(result.error||'Editor indisponível');return result;
}
$('editStyle').onclick=async()=>{try{const s=await editorRequest();$('styleFont').value=s.caption_font;$('styleColor').value=s.caption_color;$('styleFraming').value=s.framing;$('styleZoom').value=s.zoom;$('styleCaptions').checked=s.captions;$('stylePanel').checked=s.caption_panel;$('styleMusic').value=s.background_music;$('styleDialog').showModal()}catch(e){toast(e.message)}};
$('saveStyle').onclick=async()=>{try{await editorRequest('POST',{caption_font:$('styleFont').value,caption_color:$('styleColor').value,framing:$('styleFraming').value,zoom:Number($('styleZoom').value),captions:$('styleCaptions').checked,caption_panel:$('stylePanel').checked,background_music:$('styleMusic').value});$('styleDialog').close();toast('Estilo salvo para os próximos cortes. As prévias prontas foram preservadas.')}catch(e){toast(e.message)}};

let sendingClip=null;
async function reviewAction(c,action,extra={}){
 const r=await fetch('/api/review',{method:'POST',headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},body:JSON.stringify({id:c.editorId,action,title:c.title,...extra})});const data=await r.json();if(!r.ok)throw Error(data.error||'Não foi possível concluir.');return data;
}
const renderWithEditor=render;
render=function(){renderWithEditor();const visible=clips.filter(c=>c.state===filter);[...$('clipList').querySelectorAll('.clip-card')].forEach((card,i)=>{
 const c=visible[i];if(!c.creatorId||!c.editorId)return;
 for(const b of card.querySelectorAll('button')){
  if(['Aprovar','Reprovar','Voltar à revisão'].includes(b.textContent)){const action=b.textContent==='Aprovar'?'approve':b.textContent==='Reprovar'?'reject':'restore';b.onclick=async()=>{b.disabled=true;try{await reviewAction(c,action);c.state=action==='approve'?'approved':action==='reject'?'rejected':'review';save()}catch(e){toast(e.message);b.disabled=false}}}
 }
 if(c.state==='rejected')return;
 if(c.post){const p=document.createElement('p');p.className='micro';p.textContent='YouTube: '+(c.post.state||'na fila')+(c.post.error?' · '+c.post.error:'');card.append(p);return}
 const b=document.createElement('button');b.className='primary';b.textContent='Revisar e enviar privado';b.onclick=async()=>{try{const r=await fetch('/api/accounts',{headers:{'X-Spanka-Token':editorToken}});const accounts=await r.json();if(!Array.isArray(accounts)||!accounts.length)return toast('Conecte sua conta YouTube no Creator. Os canais existentes serão usados aqui.');sendingClip=c;$('sendTitle').textContent=c.title;$('sendDescription').value=c.description||'';$('sendAccount').replaceChildren();const empty=document.createElement('option');empty.value='';empty.textContent='Escolha o canal';$('sendAccount').append(empty);for(const a of accounts){const o=document.createElement('option');o.value=a.id;o.textContent=(a.title||a.name||a.channel_title||a.id)+' · '+a.id;$('sendAccount').append(o)}$('sendReviewed').checked=false;$('sendConsent').checked=false;$('sendDialog').showModal()}catch(e){toast(e.message)}};card.append(b);
});};
$('confirmPrivate').onclick=async()=>{if(!sendingClip)return;if(!$('sendAccount').value||!$('sendReviewed').checked||!$('sendConsent').checked)return toast('Escolha o canal e confirme a revisão e o envio.');$('confirmPrivate').disabled=true;try{await reviewAction(sendingClip,'send',{account_id:$('sendAccount').value,description:$('sendDescription').value,reviewed:true,consent:true});sendingClip.post={state:'queued'};sendingClip.state='approved';save();$('sendDialog').close();toast('Envio privado na fila do Creator. Aguarde a confirmação do YouTube.')}catch(e){toast(e.message)}finally{$('confirmPrivate').disabled=false}};

const renderBeforeRetry=render;
render=function(){renderBeforeRetry();const visible=clips.filter(c=>c.state===filter);[...$('clipList').querySelectorAll('.clip-card')].forEach((card,i)=>{
 const c=visible[i];if(c.kind!=='gameplay'||c.captureState!=='failed'||!c.vodUrl||!Number.isFinite(c.start)||!Number.isFinite(c.end))return;
 const retry=document.createElement('button');retry.className='secondary';retry.textContent='Tentar preparar novamente';retry.onclick=async()=>{retry.disabled=true;try{const r=await fetch('/api/gameplay',{method:'POST',headers:{'Content-Type':'application/json','X-Spanka-Token':editorToken},body:JSON.stringify({slug:c.slug,vodUrl:c.vodUrl,start:c.start,end:c.end,retry:true})});const data=await r.json();if(!r.ok)throw Error(data.error||'Falha ao retomar');c.editorId=data.id;c.captureState='editing';c.error='Retomando preparação…';save()}catch(e){toast(e.message);retry.disabled=false}};card.append(retry);
});};

// All voice cuts now use the same VOD → Creator preview path.
$('create').onclick=manualCut;

const renderBeforeOptionalEdit=render;
render=function(){renderBeforeOptionalEdit();const visible=clips.filter(c=>c.state===filter);[...$('clipList').querySelectorAll('.clip-card')].forEach((card,i)=>{
 const c=visible[i];if(!c.creatorId||!c.editorId||c.captureState!=='ready'||c.post||c.state==='rejected')return;
 const button=document.createElement('button');button.className='secondary';button.textContent='Editar';button.onclick=async()=>{button.disabled=true;try{const r=await fetch('/api/edit-clip',{method:'POST',headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},body:JSON.stringify({id:c.editorId})});const data=await r.json();if(!r.ok)throw Error(data.error||'Falha ao editar');c.captureState='editing';c.state='review';c.error='Aplicando edição opcional…';save()}catch(e){toast(e.message);button.disabled=false}};card.append(button);
});};
// One renderer and one classifier for every filter and count.
render=function(){
 const Q=SpankaQueueState,totals=Q.counts(clips),list=$('clipList');
 $('count').textContent=totals.review;$('count').setAttribute('title','Cortes prontos para revisar');
 const labels={all:'Todos',review:'Para revisar',approved:'Aprovados',pending:'Pendências',sent:'Enviados'};
 document.querySelectorAll('[data-filter]').forEach(b=>{b.textContent=labels[b.dataset.filter]+' ('+totals[b.dataset.filter]+')';b.classList.toggle('active',filter===b.dataset.filter)});
 $('queueSummary').textContent=(totals.review+totals.approved)+' vídeo(s) pronto(s) · '+totals.pending+' pendência(s) · '+totals.sent+' enviado(s)';
 const playing=new Map([...list.querySelectorAll('.clip-card')].map(card=>{const v=card.querySelector('video');return [card.dataset.clipId,v?{time:v.currentTime,playing:!v.paused}:null]}));
 list.replaceChildren();
 const visible=Q.select(clips,filter);if(!visible.length){const e=document.createElement('div');e.className='empty-list';e.textContent='Nenhum item neste filtro.';list.append(e)}
 const button=(label,fn,primary=false)=>{const b=document.createElement('button');b.className=primary?'primary':'secondary';b.textContent=label;b.onclick=fn;return b};
 for(const c of visible){
  const state=Q.status(c),card=document.createElement('article');card.className='clip-card';card.dataset.clipId=c.slug;
  const badge=document.createElement('p');badge.className='micro';badge.textContent=labels[state];card.append(badge);
  if(state==='sent'){
   const title=document.createElement('h3');title.textContent=c.title;card.append(title);const note=document.createElement('p');note.className='micro';note.textContent=c.post.local_cleaned?'Arquivos locais removidos. Histórico preservado.':'Enviado privado. Aguardando processamento para limpar os arquivos locais.';card.append(note);
   const link=document.createElement('a');link.href='https://www.youtube.com/watch?v='+encodeURIComponent(c.post.remote_id);link.target='_blank';link.rel='noopener';link.textContent='Abrir vídeo privado no YouTube ↗';card.append(link);list.append(card);continue;
  }
  if(Q.playable(c)){
   if(c.kind==='gameplay'){
    const v=document.createElement('video');v.src=c.previewUrl;v.controls=true;v.preload='metadata';v.playsInline=true;v.style.cssText='width:100%;max-height:65vh;object-fit:contain;background:#000';const old=playing.get(c.slug);if(old){v.onloadedmetadata=()=>{v.currentTime=Math.min(old.time,v.duration||old.time);if(old.playing)v.play().catch(()=>{})}}card.append(v);
   }else{const frame=document.createElement('iframe');frame.src='https://clips.twitch.tv/embed?clip='+encodeURIComponent(c.slug)+'&parent='+encodeURIComponent(location.hostname)+'&autoplay=false';frame.allowFullscreen=true;frame.title=c.title;card.append(frame)}
  }
  const input=document.createElement('input');input.value=c.title||'Corte do VOD';input.setAttribute('aria-label','Título do corte');input.onchange=()=>{c.title=input.value;c.titleEdited=true;save()};card.append(input);
  const message=c.post?.error||c.error;if(message){const p=document.createElement('p');p.className='micro';p.textContent=message;card.append(p)}
  const actions=document.createElement('div');actions.className='actions';card.append(actions);
  if(state==='review'||state==='approved'){
   if(c.creatorId){
    if(state==='review')actions.append(button('Aprovar',async()=>{try{await reviewAction(c,'approve');c.state='approved';c.creatorState='approved';save()}catch(e){toast(e.message)}},true));
    actions.append(button('Editar',async()=>{try{const r=await fetch('/api/edit-clip',{method:'POST',headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},body:JSON.stringify({id:c.editorId})});const d=await r.json();if(!r.ok)throw Error(d.error);c.captureState='editing';c.creatorState='rendering';c.state='review';c.error='Aplicando edição opcional…';save()}catch(e){toast(e.message)}}));
    actions.append(button('Enviar privado',()=>openPrivateDialog(c),true));
   }else if(state==='review')actions.append(button('Aprovar',()=>{c.state='approved';save()},true));
  }
  if(!c.post){
   const reject=button('Reprovar',async()=>{reject.disabled=true;const video=card.querySelector('video');if(video){video.pause();video.removeAttribute('src');video.load()}try{if(c.creatorId)await reviewAction(c,'reject');clips=clips.filter(x=>x.slug!==c.slug);save()}catch(e){toast(e.message);reject.disabled=false}});reject.disabled=['editing','processing','locating_vod'].includes(c.captureState);actions.append(reject);
  }
  if(state==='pending'&&c.captureState==='failed'&&c.vodUrl&&Number.isFinite(c.start)&&Number.isFinite(c.end)&&!c.post){actions.append(button('Tentar novamente',async()=>{try{const r=await fetch('/api/gameplay',{method:'POST',headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},body:JSON.stringify({slug:c.slug,vodUrl:c.vodUrl,start:c.start,end:c.end,retry:true})});const d=await r.json();if(!r.ok)throw Error(d.error);c.editorId=d.id;c.captureState='editing';c.error='Retomando corte…';save()}catch(e){toast(e.message)}}))}
  list.append(card);
 }
};
async function openPrivateDialog(c){
 try{const r=await fetch('/api/accounts',{headers:{'X-Spanka-Token':editorToken}});const accounts=await r.json();if(!accounts.length)return toast('Conecte seu canal YouTube no Creator.');sendingClip=c;$('sendTitle').textContent=c.title;$('sendDescription').value=c.description||'';$('sendAccount').replaceChildren();const empty=document.createElement('option');empty.value='';empty.textContent='Escolha o canal';$('sendAccount').append(empty);for(const a of accounts){const o=document.createElement('option');o.value=a.id;o.textContent=(a.title||a.name||a.id)+' · '+a.id;$('sendAccount').append(o)}$('sendReviewed').checked=false;$('sendConsent').checked=false;$('sendDialog').showModal()}catch(e){toast(e.message)}
}
render();

// Native Twitch clipping: no local live recording, VOD only for longer requests.
let kickRequestBusy=false;
async function routeClip(duration){
 if(kickRequestBusy)return toast('Enviando o pedido anterior…');
 showClipProgress('Conectando à KICK e localizando o trecho…');
 kickRequestBusy=true;const buttons=[...document.querySelectorAll('[data-clip-seconds]')];buttons.forEach(b=>b.disabled=true);
 try{
  const health=await (await fetch('/api/engine',{cache:'no-store'})).json();editorToken=health.token;
  const response=await fetch('/api/kick/live',{method:'POST',headers:{'X-Spanka-Token':editorToken,'Content-Type':'application/json'},body:JSON.stringify({seconds:duration,requestId:crypto.randomUUID()})});const data=await response.json();if(!response.ok)throw Error(data.error);
  localStorage.setItem('spanka-active-progress',data.id);
  showClipProgress('Pedido recebido. Baixando somente o trecho escolhido…');
  toast('Trecho KICK de '+duration+'s solicitado. Editor e legendas em preparação; aguarde a prévia.');tab('clips');await syncEditor();
 }catch(error){showClipProgress(error.message,null,'error');toast(error.message)}finally{kickRequestBusy=false;buttons.forEach(b=>b.disabled=false)}
}


// A muted mirror of the actual Twitch player, not a capture source.
const mirrorBox=document.createElement('details');mirrorBox.className='clip-card';
const mirrorTitle=document.createElement('summary');mirrorTitle.textContent='Espelho da Twitch · abrir live';mirrorBox.append(mirrorTitle);
mirrorBox.addEventListener('toggle',()=>{
 if(!mirrorBox.open){mirrorBox.querySelector('iframe')?.remove();return}
 const channel=$('channel').value.trim();if(!/^\w{1,25}$/.test(channel))return;
 const frame=document.createElement('iframe');frame.src='https://player.twitch.tv/?channel='+encodeURIComponent(channel)+'&parent='+encodeURIComponent(location.hostname)+'&muted=true&autoplay=true';frame.title='Live na Twitch';frame.allowFullscreen=true;frame.style.cssText='width:100%;aspect-ratio:16/9;border:0';mirrorBox.append(frame);
});
function refreshMirror(frame){if(frame)frame.src=frame.src}
function mirrorReloadButton(label,getFrame){const button=document.createElement('button');button.className='secondary';button.textContent=label;button.type='button';button.onclick=()=>refreshMirror(getFrame());return button}
mirrorBox.append(mirrorReloadButton('Atualizar espelho Twitch',()=>mirrorBox.querySelector('iframe')));
$('channel').addEventListener('change',()=>{if(mirrorBox.open){mirrorBox.open=false;mirrorBox.open=true}});
$('create').parentElement.append(mirrorBox);

const kickPanel=document.createElement('section');kickPanel.className='clip-card';
const kickHeading=document.createElement('h3');kickHeading.textContent='KICK · spanka-tv';kickPanel.append(kickHeading);
const kickNote=document.createElement('p');kickNote.className='micro';kickNote.textContent='Botões: 30s até 3min da live KICK → editor com legendas → revisão. Sem postagem automática.';kickPanel.append(kickNote);
const kickMirror=document.createElement('iframe');kickMirror.src='https://player.kick.com/spanka-tv?autoplay=false&muted=true';kickMirror.title='Live KICK · spanka-tv';kickMirror.allowFullscreen=true;kickMirror.style.cssText='width:100%;aspect-ratio:16/9;border:0';kickPanel.append(kickMirror);
kickPanel.append(mirrorReloadButton('Atualizar espelho KICK',()=>kickMirror));
// Retry stale/offline embedded players without reloading the editor or its jobs.
let lastMirrorRefresh=Date.now();
function refreshLiveMirrors(){refreshMirror(kickMirror);if(mirrorBox.open)refreshMirror(mirrorBox.querySelector('iframe'));lastMirrorRefresh=Date.now()}
setInterval(()=>{if(!document.hidden)refreshLiveMirrors()},120000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-lastMirrorRefresh>60000)refreshLiveMirrors()});
window.addEventListener('online',refreshLiveMirrors);
const kickOpen=document.createElement('button');kickOpen.className='primary';kickOpen.textContent='Abrir KICK · editor de clipes';kickOpen.onclick=async()=>{if(window.pywebview?.api?.kick)await window.pywebview.api.kick();else window.open('https://kick.com/spanka-tv','_blank','noopener');toast('Na live KICK, use o ícone de clipe ou C. Ajuste até 180s e publique na KICK.');};kickPanel.append(kickOpen);
$('create').parentElement.append(kickPanel);

const previousAddClip=$('addClip').onclick;
$('clipUrl').placeholder='Link do clipe KICK ou Twitch';
$('addClip').onclick=async()=>{
 const url=$('clipUrl').value.trim();if(!url.startsWith('https://kick.com/'))return previousAddClip();
 try{const r=await fetch('/api/kick/import',{method:'POST',headers:{'Content-Type':'application/json','X-Spanka-Token':editorToken},body:JSON.stringify({url})});const d=await r.json();if(!r.ok)throw Error(d.error);$('clipUrl').value='';toast('Clipe KICK enviado ao editor com legendas. Nenhuma postagem automática.');tab('clips');await syncEditor()}catch(e){toast(e.message)}
};

// Explicit clip durations replace voice-triggered clip requests.
command=function(text){handleTimerCommand(text)};
const quickClips=document.createElement('div');quickClips.className='quick-clips';quickClips.setAttribute('aria-label','Duração do clipe KICK');
for(const [duration,label] of [[15,'Clip 15s'],[30,'Clip 30s'],[45,'Clip 45s'],[60,'Clip 1min'],[75,'Clip 1min15s'],[90,'Clip 1min30s'],[105,'Clip 1min45s'],[120,'Clip 2min'],[135,'Clip 2min15s'],[150,'Clip 2min30s'],[165,'Clip 2min45s'],[180,'Clip 3min · máximo']]){
 const button=document.createElement('button');button.className='primary';button.textContent=label;button.dataset.clipSeconds=String(duration);button.onclick=()=>routeClip(duration);quickClips.append(button);
}
$('create').before(quickClips);$('create').hidden=true;$('command').hidden=true;document.querySelector('label[for="command"]')?.setAttribute('hidden','');
const voiceTitle=document.querySelector('.voice-title h3');if(voiceTitle)voiceTitle.textContent='Cortes pelos botões';const voiceHint=document.querySelector('.voice-title p');if(voiceHint)voiceHint.textContent='Escolha de 15 segundos a 3 minutos, em intervalos de 15 segundos.';

// Manual-only operation requested by the user.
command=function(){};handleTimerCommand=function(){return false};sendTimerOverlay=async function(){};
$('gameTimer').hidden=true;document.querySelector('.voice')?.setAttribute('hidden','');

// Persistent progress shown above both Studio and review views.
const clipProgress=document.createElement('section');clipProgress.className='clip-progress';clipProgress.hidden=true;clipProgress.setAttribute('aria-live','polite');
const progressLabel=document.createElement('strong');const progressBar=document.createElement('progress');progressBar.max=100;progressBar.setAttribute('aria-label','Progresso do corte');const progressDetail=document.createElement('small');
clipProgress.append(progressLabel,progressBar,progressDetail);document.querySelector('main header').after(clipProgress);
function showClipProgress(message,value=null,state='working'){
 clipProgress.hidden=false;clipProgress.dataset.state=state;progressLabel.textContent=state==='reconnecting'?'Reconectando ao motor…':state==='sent'?'✓ Enviado privado ao YouTube':state==='ready'?'✓ Pronto para revisar':state==='error'?'Não foi possível concluir':'Preparando seu clipe…';progressDetail.textContent=message;
 if(Number.isFinite(value)){progressBar.value=Math.max(0,Math.min(100,value))}else progressBar.removeAttribute('value');
}
let progressPolling=false;
async function pollClipProgress(){
 if(progressPolling||kickRequestBusy)return;progressPolling=true;
 try{
  if(!editorToken){const h=await fetch('/api/engine',{cache:'no-store'});if(!h.ok)throw Error();editorToken=(await h.json()).token;if(!editorToken)throw Error()}
  const r=await fetch('/api/jobs',{headers:{'X-Spanka-Token':editorToken},cache:'no-store'});if(!r.ok){if([401,403].includes(r.status))editorToken='';throw Error()}const jobs=await r.json();
  const active=jobs.find(j=>['queued','rendering'].includes(j.state)&&!j.deleted);const id=localStorage.getItem('spanka-active-progress');const job=active||jobs.find(j=>j.id===id);
  if(!job){clipProgress.hidden=true;localStorage.removeItem('spanka-active-progress');return}
  if(active)localStorage.setItem('spanka-active-progress',active.id);
  if(job.state==='sent'){
   showClipProgress('Envio concluído. Abra o vídeo privado na aba Enviados.',100,'sent');
  }
  else if(job.state==='ready')showClipProgress('Seu clipe está na fila. Assista e confirme o envio quando quiser.',100,'ready');
  else if(['error','interrompido'].includes(job.state))showClipProgress(job.message||'Confira a fila e tente novamente.',0,'error');
  else showClipProgress(job.message||'Pedido na fila…',typeof job.progress==='number'?job.progress:null);
 }catch{if(localStorage.getItem('spanka-active-progress'))showClipProgress('Aguardando o motor responder. Seus clipes continuam na fila.',null,'reconnecting')}finally{progressPolling=false}
}
setInterval(pollClipProgress,1500);pollClipProgress();
