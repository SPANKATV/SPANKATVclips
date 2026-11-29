from publication_text import description_with_promotion
"""Publish only the requested VOD excerpt to the review queue. Editing is optional."""
from pathlib import Path
import shutil,time
import media
from store import Store

def ready_cut(engine,identifier,source,offset,duration,data):
    folder=engine.clips/identifier;cut=folder/'corte-original.mp4'
    engine.journal.update(identifier,'rendering',message='Recortando o intervalo pedido, sem aplicar edição…',progress=50)
    media.run(['-ss',str(offset),'-i',source,'-t',str(duration),'-map','0:v:0','-map','0:a:0?','-c:v','libx264','-preset','veryfast','-crf','17','-c:a','aac','-b:a','192k','-movflags','+faststart',cut])
    info=media.probe(cut)
    if abs(info['duration']-duration)>1:raise ValueError('O corte não ficou com a duração solicitada.')
    db=Store(Path(data)/'creator.sqlite3');title='Clipe do VOD · '+time.strftime('%d/%m %H:%M')+' | SPANKATV'
    item=db.add('item',title=title,title_options=[title],description=description_with_promotion('Trecho da minha gameplay.\n\n#SPANKATV #Gameplay'),hashtags=['#SPANKATV','#Gameplay'],tags=['SPANKATV','Gameplay'],format='short' if info['height']>info['width'] else 'long',mode='authorized',source_workflow='local',media_rights='user_managed',rights_note='',voice='original',preserve_voice=True,captions=False,caption_font='Montserrat',caption_color='white',caption_panel=False,translate_captions=False,framing='fit',zoom=1.0,start=0,end=duration,made_for_kids=False,synthetic_media=False,language='pt-BR',state='review',message='Corte original pronto. Edição é opcional.',spankatvclips_id=identifier,script='',thumbnail_text='',background_music='')
    dest=Path(data)/'items'/item['id'];dest.mkdir(parents=True,exist_ok=True);original=dest/'source.mp4';shutil.move(str(cut),original)
    thumb=dest/'thumbnail.jpg';media.thumbnail(original,thumb,'',min(2,duration/2),Path(data).parents[1]/'fonts')
    relative=original.relative_to(data).as_posix();thumbnail=thumb.relative_to(data).as_posix()
    db.update(item['id'],{'source_file':relative,'source_info':info,'output':relative,'thumbnail':thumbnail,'output_digest':media.digest(original),'duration':duration,'progress':100})
    engine.journal.update(identifier,'ready',creator_id=item['id'],output=str(original.resolve()),title=title,message='Corte original pronto. Clique em Editar apenas se quiser aplicar o estilo do Creator.',edited=False,progress=100)
    source.unlink(missing_ok=True)
    return item
