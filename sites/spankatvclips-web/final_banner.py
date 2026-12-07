"""Manual end card after final editing. Never replaces the source or cover."""
import shutil,uuid
import spanka_media as media
from channel_outro import append_outro

def prepare(bridge,engine,identifier):
    item=bridge.item(identifier)
    job=next(j for j in engine.journal.list() if j['id']==identifier)
    if job['state']!='ready':raise ValueError('Aguarde a edição terminar.')
    if any(bridge.db.receipt(item['id'],p) for p in ('youtube','tiktok')):raise ValueError('Este vídeo já tem envio registrado.')
    if item.get('channel_outro_applied'):raise ValueError('O banner já está aplicado nesta versão.')
    source=bridge.data/item['output']
    if not source.is_file():raise ValueError('A prévia não está disponível.')
    return item,source

def render(bridge,engine,identifier,prepared):
    item,source=prepared
    try:
        folder=source.parent/('banner-'+uuid.uuid4().hex[:10]);folder.mkdir()
        output=folder/'output.mp4';shutil.copy2(source,output)
        engine.journal.update(identifier,'rendering',progress=20,message='Renderizando banner de 6 segundos. Prévia anterior preservada…')
        report=append_outro(output,encoder='h264_nvenc' if media.nvenc_available() else 'libx264')
        bridge.db.update(item['id'],{'output':output.relative_to(bridge.data).as_posix(),'output_digest':media.digest(output),'duration':report['duration'],'channel_outro_applied':True,'channel_outro_seconds':6,'banner_base_output':source.relative_to(bridge.data).as_posix()},edit=True,expected=item['revision'])
        engine.journal.update(identifier,'ready',output=str(output.resolve()),progress=100,message='Banner aplicado. Revise e envie quando quiser.')
    except Exception:
        engine.journal.update(identifier,'ready',output=str(source.resolve()),message='Falha ao aplicar banner. Edição e capa anteriores preservadas.')
        raise
