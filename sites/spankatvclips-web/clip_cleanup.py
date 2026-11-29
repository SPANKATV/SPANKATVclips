"""Remove only this clip's exclusive local media; preserve sent receipts."""
from pathlib import Path
import re,shutil,time
MEDIA_FIELDS=('source_file','output','thumbnail','caption_file')
def checked_folder(root,identifier,pattern):
    root=Path(root).resolve()
    if not re.fullmatch(pattern,str(identifier)):raise ValueError('Identificador de pasta inválido.')
    folder=root/identifier
    if folder.resolve().parent!=root or folder.is_symlink() or (hasattr(folder,'is_junction') and folder.is_junction()):raise ValueError('Pasta fora da área de clipes.')
    if folder.exists():
        for p in folder.rglob('*'):
            if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):raise ValueError('A pasta contém vínculo externo; limpeza interrompida.')
    return folder

def remove_media(engine,db,data,job,item):
    data=Path(data).resolve();folder=checked_folder(data/'items',item['id'],r'[a-f0-9]{24}');work=checked_folder(engine.clips,job['id'],r'[a-f0-9]{16}')
    for other in db.list():
        if other['id']==item['id']:continue
        refs=[other.get(k) for k in MEDIA_FIELDS]+[(other.get('episode_captions') or {}).get('source_file')]
        for value in refs:
            if not isinstance(value,str) or not value or '://' in value:continue
            target=(data/value).resolve()
            try:target.relative_to(folder)
            except ValueError:continue
            raise ValueError('A origem é usada por outro corte; ela foi preservada.')
    removed=0
    for target in (folder,work):
        if target.exists():
            removed+=sum(p.stat().st_size for p in target.rglob('*') if p.is_file())
            for attempt in range(4):
                try:shutil.rmtree(target);break
                except FileNotFoundError:break
                except PermissionError:
                    if attempt==3:raise ValueError('Feche a reprodução deste corte para concluir a exclusão.') from None
                    time.sleep(.15)
    return removed

def reject_and_purge(engine,db,data,job,item):
    if any(p.get('item_id')==item['id'] for p in db.receipts()):raise ValueError('Há um envio registrado; confira o histórico.')
    if item['state']=='rendering' or job['state'] in ('queued','rendering'):raise ValueError('Aguarde o processamento terminar antes de reprovar.')
    if item.get('record_kind')=='item':item=db.reject_item(item['id'],item['revision'])
    if item.get('state')!='rejected':raise ValueError('Este item não está reprovado.')
    removed=remove_media(engine,db,data,job,item)
    with db.connect() as connection:connection.execute('DELETE FROM records WHERE id=? AND kind=?',(item['id'],'deleted_item'))
    with engine.journal.connect() as connection:connection.execute('DELETE FROM clips WHERE id=?',(job['id'],))
    return removed

def archive_sent(engine,db,data,job,item,receipt):
    processed=receipt.get('processing_status')=='succeeded' or receipt.get('upload_status')=='processed'
    if not (receipt.get('state')=='uploaded' and receipt.get('remote_id') and receipt.get('actual_privacy')=='private' and processed):raise ValueError('Aguardando confirmação do vídeo privado e processado.')
    removed=remove_media(engine,db,data,job,item)
    if item.get('record_kind')=='item':db.delete_item(item['id'],item['revision'])
    db.update(item['id'],{'state':'uploaded','source_file':None,'output':None,'thumbnail':None,'caption_file':None,'episode_captions':None,'approved_revision':None,'message':'Enviado privado; mídia local removida. Histórico preservado.'})
    db.update_post(item['id'],'youtube',local_cleaned=True,local_cleaned_at=time.time(),local_removed_bytes=removed)
    engine.journal.update(job['id'],'sent',output=None,progress=100,url=receipt.get('url') or 'https://www.youtube.com/watch?v='+receipt['remote_id'],message='Enviado privado. Arquivos locais removidos; histórico preservado.')
    return removed
