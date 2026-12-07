"""Non-destructive trimming of an existing preview; never uploads."""
import math,uuid
from pathlib import Path
import spanka_media as media

def bounds(start,end,duration):
    start=float(start);end=float(end)
    if not all(math.isfinite(v) for v in (start,end,duration)) or not 0<=start<end<=duration+.05 or end-start<1:
        raise ValueError('Selecione pelo menos 1 segundo dentro do vídeo.')
    return start,min(end,duration)

def prepare(bridge,engine,identifier,start,end):
    item=bridge.item(identifier)
    job=next(j for j in engine.journal.list() if j['id']==identifier)
    if job['state']!='ready':raise ValueError('Aguarde a preparação atual terminar.')
    if bridge.db.receipt(item['id'],'youtube') or bridge.db.receipt(item['id'],'tiktok'):raise ValueError('Este vídeo já tem envio registrado.')
    source=bridge.data/item['output'];info=media.probe(source)
    duration=info['duration']-float(item.get('channel_outro_seconds') or 0) if item.get('channel_outro_applied') else info['duration']
    start,end=bounds(start,min(float(end),duration),duration)
    return item,source,start,end

def render(bridge,engine,identifier,prepared):
    item,source,start,end=prepared
    try:
        folder=bridge.data/'items'/item['id']/('trim-'+uuid.uuid4().hex[:10]);folder.mkdir()
        output=folder/'output.mp4'
        encoder=['-c:v','h264_nvenc','-preset','p3','-cq','18'] if media.nvenc_available() else ['-c:v','libx264','-preset','veryfast','-crf','17']
        engine.journal.update(identifier,'rendering',message='Salvando intervalo escolhido…',progress=40)
        media.run(['-ss',start,'-i',source,'-t',end-start,'-map','0:v:0','-map','0:a:0?',*encoder,'-c:a','aac','-b:a','192k','-movflags','+faststart',output])
        info=media.probe(output)
        if abs(info['duration']-(end-start))>.2:raise ValueError('Duração final diferente do intervalo escolhido.')
        fresh=bridge.db.get(item['id'])
        if fresh['revision']!=item['revision']:raise ValueError('O vídeo mudou durante o corte; versão anterior preservada.')
        original_start=float(item.get('start') or 0)
        bridge.db.update(item['id'],{'output':output.relative_to(bridge.data).as_posix(),'output_digest':media.digest(output),'duration':info['duration'],'start':original_start+start,'end':original_start+end,'caption_file':None,'channel_outro_applied':False,'channel_outro_seconds':0,'banner_base_output':None,'state':'review','message':'Intervalo ajustado. Assista antes de enviar.'},edit=True,expected=item['revision'])
        engine.journal.update(identifier,'ready',output=str(output.resolve()),progress=100,message='Corte ajustado e pronto para revisar.')
    except Exception as exc:
        engine.journal.update(identifier,'ready',output=str(source.resolve()),message='Não foi possível ajustar: '+str(exc)+'. Prévia anterior preservada.')
