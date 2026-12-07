let token='';
const byId=id=>document.getElementById(id);
async function api(path,body){
 const r=await fetch(path,{method:body?'POST':'GET',headers:{'X-Spanka-Token':token,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
 const d=await r.json();if(!r.ok)throw Error(d.error||'Não foi possível conectar.');return d;
}
async function refresh(){
 const s=await api('/api/youtube/status');
 byId('status').textContent=s.configured?'Escolha seu canal ou reconecte pelo Google.':'O aplicativo OAuth ainda não está configurado neste computador.';
 byId('connect').disabled=!s.configured;byId('account').replaceChildren();
 for(const a of s.accounts||[]){const o=document.createElement('option');o.value=a.id;o.textContent=a.name||a.title||a.id;byId('account').append(o);if(a.id==='UCLIPlpA9qDHxNk2hzN9MLJw')o.selected=true;}
 byId('verify').disabled=!byId('account').value;
}
async function act(button,fn){button.disabled=true;byId('message').textContent='Aguarde…';try{await fn();}catch(e){byId('message').textContent=e.message;}finally{button.disabled=false;}}
byId('connect').onclick=()=>act(byId('connect'),async()=>{const d=await api('/api/youtube/begin',{});const url=new URL(d.url);if(url.origin!=='https://accounts.google.com')throw Error('Endereço de autorização inválido.');byId('authorize').href=d.url;byId('authorize').hidden=false;byId('message').textContent='Clique em Continuar no Google e escolha SPANKATV.';});
byId('verify').onclick=()=>act(byId('verify'),async()=>{const d=await api('/api/youtube/verify',{account_id:byId('account').value});byId('message').textContent='Conexão confirmada: '+(d.name||d.id);});
(async()=>{try{token=(await fetch('/api/engine').then(r=>r.json())).token;await refresh();}catch(e){byId('message').textContent=e.message;}})();
