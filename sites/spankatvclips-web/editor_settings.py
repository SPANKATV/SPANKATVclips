"""Editing presets shared with the installed Creator; no account data here."""
import json,math
from pathlib import Path
DEFAULT={'caption_font':'Montserrat','caption_color':'white','caption_panel':False,'captions':True,'framing':'blur','zoom':1.0,'background_music':''}
def validate(values):
    import media
    result=dict(DEFAULT)
    for k in DEFAULT:
        if k in values:result[k]=values[k]
    if result['caption_font'] not in media.CAPTION_FONTS or result['caption_color'] not in media.CAPTION_COLORS:raise ValueError('Estilo de legenda inválido.')
    if result['framing'] not in ('fit','blur','center','left','right','spanka_face_top','spanka_face_top_wide'):raise ValueError('Enquadramento inválido.')
    result['zoom']=float(result['zoom'])
    if not math.isfinite(result['zoom']) or not 1<=result['zoom']<=1.25:raise ValueError('Zoom deve ficar entre 1 e 1,25.')
    if not all(type(result[k]) is bool for k in ('caption_panel','captions')):raise ValueError('Opção inválida.')
    if result['background_music'] not in ('',media.BAOSHUN_TRACK):raise ValueError('Trilha inválida.')
    return result

def load(home,db):
    values={}
    projects=db.list('project')
    if projects:
        project=projects[0];profile=next((p for p in project.get('niche_profiles',[]) if p.get('id')==project.get('active_niche')), {})
        values={k:v for k,v in profile.items() if k in DEFAULT}
    path=Path(home)/'editor-settings.json'
    if path.exists():values.update(json.loads(path.read_text(encoding='utf-8')))
    return validate(values)
