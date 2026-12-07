// Separate local-recording workspace. Existing live buttons remain unchanged.
const nav=document.querySelector('aside nav');
const button=document.createElement('button');button.dataset.tab='offline';button.textContent='▣ Jogar sem live';nav.append(button);
const panel=document.createElement('section');panel.id='offline';panel.className='tab';panel.hidden=true;
panel.innerHTML=`<p class="eyebrow">SUA GAMEPLAY, SEM TRANSMITIR</p><h1>Jogar sem live.</h1>
<div class="panel"><h2>1. Grave no OBS</h2><p>Antes de jogar, clique em <b>Iniciar gravação</b> no OBS. Ao terminar, pare a gravação. Esta aba não grava sua tela nem inicia uma transmissão.</p><p>Observe o tempo da gravação e anote suas jogadas. Sem uma gravação, não é possível recuperar o que aconteceu.</p></div>
<form id="offline-form" class="panel"><h2>2. Separe os momentos</h2><label for="offline-path">Caminho completo da gravação neste PC</label><input id="offline-path" required placeholder="C:\\Users\\SeuNome\\Videos\\gameplay.mkv"><p class="micro">No Explorador, use “Copiar como caminho” no vídeo. O arquivo original será preservado.</p>
<label for="offline-start">Começar em (hh:mm:ss ou segundos)</label><input id="offline-start" value="00:00:00" required>
<label for="offline-duration">Duração de cada corte</label><select id="offline-duration"></select>
<label for="offline-count">Quantidade</label><select id="offline-count"><option value="1">1 corte</option><option value="2">2 cortes consecutivos, sem sobreposição</option></select>
<p id="offline-size" role="status"></p><p class="micro">Estimativa a 6.000 kbps de vídeo + 160 kbps de áudio; depende da sua configuração do OBS. Cortar não reduz o espaço da gravação original.</p><button class="primary" type="submit">Preparar cortes para revisão</button><p id="offline-status" role="status"></p></form>`;
document.querySelector('main footer').before(panel);
const durations=[...Array.from({length:12},(_,i)=>(i+1)*15),300,600,900,1800];
const select=document.getElementById('offline-duration');
for(const seconds of durations){const o=document.createElement('option');o.value=seconds;o.textContent=seconds<60?seconds+' segundos':Math.floor(seconds/60)+' min'+(seconds%60?' '+seconds%60+' s':'');o.selected=seconds===300;select.append(o);}
const count=document.getElementById('offline-count');
function estimate(){const seconds=Number(select.value)*Number(count.value);document.getElementById('offline-size').textContent=`Total: ${seconds/60} min · aproximadamente ${Math.round(seconds*6160000/8/1000000)} MB em cortes adicionais.`;}
select.onchange=count.onchange=estimate;estimate();
button.onclick=()=>{document.querySelectorAll('.tab').forEach(e=>e.hidden=e!==panel);document.querySelectorAll('[data-tab]').forEach(e=>e.classList.toggle('active',e===button));document.getElementById('breadcrumb').textContent='Jogar sem live';};
document.getElementById('offline-form').onsubmit=async e=>{
 e.preventDefault();const status=document.getElementById('offline-status');const submit=e.submitter;submit.disabled=true;
 try{
  const raw=document.getElementById('offline-start').value.trim();
  if(!/^\d+(?::[0-5]\d){0,2}$/.test(raw))throw Error('Use segundos ou o formato hh:mm:ss.');
  const start=raw.split(':').reduce((a,b)=>a*60+Number(b),0);
  const health=await (await fetch('/api/engine',{cache:'no-store'})).json();
  const r=await fetch('/api/offline/cuts',{method:'POST',headers:{'Content-Type':'application/json','X-Spanka-Token':health.token},body:JSON.stringify({path:document.getElementById('offline-path').value.trim().replace(/^"|"$/g,''),start,duration:Number(select.value),count:Number(count.value)})});
  const result=await r.json();if(!r.ok)throw Error(result.error);status.textContent=result.message+' Acompanhe em Meus clipes. Nada será publicado automaticamente.';
 }catch(error){status.textContent=error.message;}finally{submit.disabled=false;}
};
