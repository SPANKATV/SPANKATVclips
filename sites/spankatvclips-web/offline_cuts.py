"""Cut an existing local recording. Never starts OBS or deletes the recording."""
from pathlib import Path
import math

DURATIONS=tuple(range(15,181,15))+(300,600,900,1800)

def plan(path,start,duration,count,probe):
    source=Path(path).expanduser().resolve()
    if not source.is_file() or source.suffix.lower() not in ('.mp4','.mkv','.mov','.webm'):
        raise ValueError('Escolha uma gravação MP4, MKV, MOV ou WebM existente neste PC.')
    start=float(start);duration=int(duration);count=int(count)
    if not math.isfinite(start) or start<0 or duration not in DURATIONS or not 1<=count<=2:
        raise ValueError('Escolha uma duração disponível e um ou dois cortes.')
    total=float(probe(source)['duration'])
    if start+duration*count>total+0.05:
        raise ValueError('O intervalo ultrapassa o final da gravação. Reduza a duração ou escolha um corte.')
    return source,[(start+i*duration,duration) for i in range(count)]

def run(engine,identifier,source,start,duration,data):
    try:
        import cut_only
        (engine.clips/identifier).mkdir(parents=True,exist_ok=True)
        cut_only.ready_cut(engine,identifier,source,start,duration,data,preserve_source=True)
    except Exception as exc:
        engine.journal.update(identifier,'error',message=str(exc) if isinstance(exc,ValueError) else 'Falha no corte local. A gravação original foi preservada.')
