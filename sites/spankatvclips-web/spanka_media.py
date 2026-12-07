"""Media production for original/licensed inputs. No watermark removal."""
from pathlib import Path
import difflib,hashlib,json,math,os,re,subprocess,textwrap,unicodedata
import av,imageio_ffmpeg
from functools import lru_cache

_NVENC_DISABLED_UNTIL=0

def nvenc_available():
    import time
    return time.monotonic()>=_NVENC_DISABLED_UNTIL and _probe_nvenc_available()

@lru_cache(maxsize=1)
def _probe_nvenc_available():
    import tempfile
    try:
        with tempfile.TemporaryDirectory(prefix='spanka-encoder-') as tmp:
            run(['-f','lavfi','-i','color=s=256x256:r=30','-t','0.2','-c:v','h264_nvenc','-preset','p3','-an',Path(tmp)/'probe.mp4'])
        return True
    except ValueError:return False

BAOSHUN_TRACK='baoshunmusic-dark-electronic-207913.mp3'
AUTHORIAL_VOICE='antonio_online'


def ducked_music_mix(speech):
    return (f';[{speech}]asplit=2[dry][key];'
            '[m][key]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=350:makeup=1[ducked];'
            '[dry][ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.97:level=0[mix]')


def narrate_authorial(script, output):
    import asyncio
    import edge_tts

    try:
        asyncio.run(edge_tts.Communicate(script,'pt-BR-AntonioNeural',rate='+2%').save(str(output)))
    except Exception as exc:
        raise ValueError('A narração online ficou indisponível. Confira a conexão e tente novamente.') from exc


def with_background_music(item, data):
    prepared=dict(item)
    filename=item.get('background_music')
    if not filename:return prepared
    if filename!=BAOSHUN_TRACK:raise ValueError('Selecione uma trilha disponível no editor.')
    track=data/'audio-library'/filename
    if not track.is_file():raise ValueError('A trilha Dark Electronic está ausente. Escolha Sem música ou restaure o MP3.')
    prepared['background_music_path']=str(track)
    return prepared

def probe(path):
    with av.open(str(path)) as c:
        v=next((s for s in c.streams if s.type=='video'),None)
        duration=float(c.duration/av.time_base) if c.duration else 0
        if not v or not math.isfinite(duration) or duration<=0:raise ValueError('Arquivo de vídeo inválido ou sem duração.')
        return {'duration':duration,'width':v.width,'height':v.height,'fps':float(v.average_rate) if v.average_rate else None,'audio':any(s.type=='audio' for s in c.streams)}

def quality_report(path, expected_duration, width=1080, height=1920, expect_audio=True):
    info=probe(path)
    checks={'dimensions':info['width']==width and info['height']==height,
            'duration':abs(info['duration']-expected_duration)<=1,
            'audio':not expect_audio or info['audio']}
    with av.open(str(path)) as container:
        checks['first_frame_decodes']=next(container.decode(video=0),None) is not None
    return {'technical_pass':all(checks.values()),'checks':checks,'media':info,
            'editorial_review':'pending','copyright_check':'not_performed'}
def run(args,on_progress=None):
    import time
    global _NVENC_DISABLED_UNTIL
    args=list(map(str,args));target=Path(args[-1]);started=time.monotonic();changed=started;previous=-1
    progress_file=target.with_suffix('.encode-progress.txt') if on_progress else None
    command=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
        '-threads','1','-filter_threads','1','-filter_complex_threads','1',*(['-progress',str(progress_file),'-stats_period','2'] if progress_file else []),*args[:-1],'-threads','1',args[-1]]
    process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
    stalled=False
    while True:
        try:
            _,stderr=process.communicate(timeout=5)
            break
        except subprocess.TimeoutExpired:
            now=time.monotonic()
            if progress_file and progress_file.exists():
                try:
                    matches=re.findall(r'out_time_us=(\d+)',progress_file.read_text(errors='replace'))
                    if matches:on_progress(int(matches[-1])/1000000)
                except (OSError,ValueError):pass
            try:size=target.stat().st_size
            except OSError:size=0
            if size>previous:previous=size;changed=now
            # A broken encoder can stay alive forever without writing a frame.
            # Kill only this child; render() can then try the CPU encoder once.
            if now-changed>60 or now-started>1200:
                stalled=True;process.kill();_,stderr=process.communicate();break
    if stalled and 'h264_nvenc' in args:
        _NVENC_DISABLED_UNTIL=time.monotonic()+300
        _probe_nvenc_available.cache_clear()
    if stalled or process.returncode:
        diagnostic='encoder_stalled_without_output_progress' if stalled else re.sub(r'https?://\S+','[URL]',stderr or '')
        try:target.with_suffix('.render-error.log').write_text(diagnostic,encoding='utf-8')
        except OSError:pass
        raise ValueError('O exportador parou de avançar. Fonte preservada; tentando a alternativa disponível.' if stalled else 'O processamento do vídeo falhou. Fonte preservada; diagnóstico salvo junto da prévia.')

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''):h.update(block)
    return h.hexdigest()
def clean_text(text):return str(text).replace('\\','').replace('{','').replace('}','').replace('\n',' ')
def stamp(sec):
    ms=round(sec*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def asstime(sec):
    cs=round(sec*100);return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'
CAPTION_FONTS=('Arial','Montserrat','Bebas Neue')
CAPTION_COLORS={'cyan':'&H00FFFF00','yellow':'&H0000FFFF','pink':'&H00D960FF','white':'&H00FFFFFF'}

def visual_filter(info,width,height,framing='fit',zoom=1.0,webcam_region=None):
    if framing in ('spanka_face_top','spanka_face_top_wide','face_top_region') and width<height:
        # Calibrated against SPANKATV's 16:9 broadcast: camera at bottom left.
        if abs(info['width']/info['height']-16/9)>.03:
            raise ValueError('O modelo de webcam precisa de uma fonte horizontal 16:9.')
        even=lambda n:max(2,int(n)//2*2)
        region=(0,512,358,200) if framing=='spanka_face_top_wide' else (20,505,120,215)
        if framing=='face_top_region':
            if not isinstance(webcam_region,(list,tuple)) or len(webcam_region)!=4:raise ValueError('Área de webcam não confirmada.')
            a,b,c,d=webcam_region
            if min(a,b)<0 or min(c,d)<=0 or a+c>1.00001 or b+d>1.00001:raise ValueError('Área de webcam inválida.')
            region=(a*1280,b*720,c*1280,d*720)
        x,y,w,h=[even(v) for v in (info['width']*region[0]/1280,info['height']*region[1]/720,info['width']*region[2]/1280,info['height']*region[3]/720)]
        shift=32 if x+w<=info['width']*.35 else -32 if x>=info['width']*.65 else 0
        game_crop=f"crop=1080:1320:x='min(max((iw-ow)/2+({shift}),0),iw-ow)':y=0"
        if w/h>=1.4:
            return (f'split=2[game][cam];[cam]crop={w}:{h}:{x}:{y},'
                    'scale=1080:600:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:600,setsar=1[top];'
                    '[game]scale=1080:1320:force_original_aspect_ratio=increase:flags=lanczos,'
                    f'{game_crop},setsar=1[bottom];[top][bottom]vstack=inputs=2')
        return (f'split=3[game][cam][wash];[cam]crop={w}:{h}:{x}:{y},'
                'scale=1080:600:force_original_aspect_ratio=decrease:flags=lanczos[face];'
                f'[wash]crop={w}:{h}:{x}:{y},scale=1080:600:force_original_aspect_ratio=increase,'
                'crop=1080:600,boxblur=24:2[back];[back][face]overlay=(W-w)/2:(H-h)/2,setsar=1[top];'
                '[game]scale=1080:1320:force_original_aspect_ratio=increase:flags=lanczos,'
                f'{game_crop},setsar=1[bottom];[top][bottom]vstack=inputs=2')
    if framing=='blur':
        return (f'split[background][picture];[background]scale={width}:{height}:force_original_aspect_ratio=increase,'
                f'crop={width}:{height},boxblur=24:2[back];[picture]scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2[front];'
                '[back][front]overlay=(W-w)/2:(H-h)/2,setsar=1')
    if framing not in ('fit','center','left','right') or not 1<=float(zoom)<=1.25:raise ValueError('Enquadramento ou zoom inválidos.')
    prefix=''
    if framing!='fit' or zoom>1:
        w=info['width']/zoom;h=info['height']/zoom;ratio=width/height
        if framing!='fit':
            if w/h>ratio:w=h*ratio
            else:h=w/ratio
        w=max(2,int(w)//2*2);h=max(2,int(h)//2*2)
        x=0 if framing=='left' else info['width']-w if framing=='right' else (info['width']-w)//2
        y=(info['height']-h)//2
        prefix=f'crop={w}:{h}:{x}:{y},'
    return prefix+f'scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=0x11121d,setsar=1'

def caption_phrases(segments, max_words=4, max_chars=24):
    """Short readable phrases; preserve word timing when supplied by the ASR.

    Segment-only timing is proportionally estimated, not forced alignment.
    """
    # SPANKATVclips supplies one timestamped word per segment. Join adjacent
    # words before grouping, retaining every real ASR boundary; otherwise the
    # caption flickers one word at a time despite the four-word preset.
    normalized=[];pending=[]
    def flush_words():
        if pending:
            normalized.append({'start':pending[0]['start'],'end':pending[-1]['end'],
                               'text':' '.join(w['text'] for w in pending),
                               'words':[dict(w) for w in pending]})
            pending.clear()
    for segment in segments:
        a=float(segment['start']);b=float(segment['end'])
        tokens=clean_text(segment['text']).split()
        if not math.isfinite(a) or not math.isfinite(b) or b<=a:continue
        if len(tokens)==1 and not segment.get('words'):
            if pending and (a-pending[-1]['end']>.35 or a<pending[-1]['end']-.02):
                flush_words()
            pending.append({'text':tokens[0],'start':a,'end':b})
        else:
            flush_words();normalized.append(segment)
    flush_words()
    phrases=[]
    for segment in normalized:
        start=float(segment['start']);end=float(segment['end'])
        if end<=start:continue
        words=clean_text(segment['text']).split()
        if not words:continue
        aligned=segment.get('words') or []
        exact=(len(aligned)==len(words) and all(
            isinstance(w,dict) and 'start' in w and 'end' in w
            for w in aligned))
        weights=[max(1,len(w)) for w in words];total=sum(weights);cursor=start
        timed=[]
        for index,word in enumerate(words):
            stop=cursor+(end-start)*weights[index]/total
            a=max(start,float(aligned[index]['start'])) if exact else cursor
            b=min(end,float(aligned[index]['end'])) if exact else stop
            timed.append((word,a,b));cursor=stop
        group=[]
        for word,a,b in timed:
            if group and (len(group)>=max_words or len(' '.join(w[0] for w in group))+1+len(word)>max_chars):
                phrases.append({'start':group[0][1],'end':group[-1][2],'text':' '.join(w[0] for w in group)})
                group=[]
            group.append((word,a,b))
            if word.endswith(('.', '!', '?', ';', ':')):
                phrases.append({'start':group[0][1],'end':group[-1][2],'text':' '.join(w[0] for w in group)})
                group=[]
        if group:phrases.append({'start':group[0][1],'end':group[-1][2],'text':' '.join(w[0] for w in group)})
    return [p for p in phrases if p['end']>p['start']]


def make_ass(path,segments,width,height,font='Montserrat',color='cyan',*,margin_bottom=None,preset='spankatv_red'):
    if font not in CAPTION_FONTS:raise ValueError('Fonte de legenda inválida.')
    if color not in CAPTION_COLORS:raise ValueError('Cor de legenda inválida.')
    size=round(width*.078) if height>width else round(height*.065)
    margin=round(height*.14) if margin_bottom is None else int(margin_bottom)
    if not 0<=margin<height:raise ValueError('Posição de legenda inválida.')
    if preset=='spanka_motion_v1':
        from editing_effects import write_captions
        write_captions(path,caption_phrases(segments),width,height,margin,font,CAPTION_COLORS[color],clean_text,asstime)
        path.with_suffix('.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(s["start"])} --> {stamp(s["end"])}\n{s["text"]}' for i,s in enumerate(segments)),encoding='utf-8-sig')
        return
    if preset=='spankatv_red':
        from caption_reference import write
        write(path,caption_phrases(segments),width,height,margin,clean_text,asstime)
        path.with_suffix('.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(s["start"])} --> {stamp(s["end"])}\n{s["text"]}' for i,s in enumerate(segments)),encoding='utf-8-sig')
        return
    rows=['[Script Info]',f'PlayResX: {width}',f'PlayResY: {height}','WrapStyle: 0','[V4+ Styles]','Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',f'Style: Main,Arial,{size},&H00FFFFFF,&H000000FF,&H00000000,&H70000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,{round(height*.14)},1','[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    rows=[row.replace(f',{round(height*.14)},1',f',{margin},1') if row.startswith('Style:') else row for row in rows]
    for s in caption_phrases(segments):
        words=clean_text(s['text']).upper().split()
        duration=max(180,round((s['end']-s['start'])*1000))
        weight=sum(max(1,len(w)) for w in words) or 1;cursor=0;animated=[]
        for index,word in enumerate(words):
            stop=cursor+duration*max(1,len(word))/weight
            accent=CAPTION_COLORS[color] if index%2==0 else CAPTION_COLORS['pink']
            slash=chr(92)
            tags=(r'{\rMain\fscx88\fscy88\t(0,90,\fscx108\fscy108)\t(90,180,\fscx100\fscy100)\fad(25,65)\c&H00FFFFFF&'
                  +f'{slash}t({round(cursor)},{round(cursor+35)},{slash}c{accent})'
                  +f'{slash}t({round(stop)},{round(stop+60)},{slash}c&H00FFFFFF&)'+ '}')
            animated.append(tags+word);cursor=stop
        split=None
        if height>width and len(' '.join(words))>16 and len(words)>1:
            split=min(range(1,len(words)),key=lambda n:abs(len(' '.join(words[:n]))-len(' '.join(words[n:]))))
        def lines(tokens):
            return (' '.join(tokens[:split])+r'\N'+' '.join(tokens[split:])) if split else ' '.join(tokens)
        text=lines(animated)
        rows.append(f'Dialogue: 1,{asstime(s["start"])},{asstime(s["end"])},Main,,0,0,0,,{text}')
    rows=[row.replace('Style: Main,Arial,','Style: Main,'+font+',') for row in rows]
    path.write_text('\n'.join(rows),encoding='utf-8-sig')
    path.with_suffix('.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(s["start"])} --> {stamp(s["end"])}\n{s["text"]}' for i,s in enumerate(segments)),encoding='utf-8-sig')
def add_reference_hook(path,segments,headline=''):
    """Brief red hook at the split, quoting actual ASR; editorial review required."""
    if not segments and not headline:return
    words=clean_text(headline or segments[0]['text']).upper().split()[:8]
    lines=textwrap.wrap(' '.join(words),width=25,max_lines=2,placeholder='…')
    if not lines:return
    stop=4 if headline else min(5,max(2.5,float(segments[0]['end'])))
    text=r'\N'.join(lines)
    box=r'{\an7\pos(90,535)\p1\bord0\shad0\1c&H1919B8&\fad(100,180)}m 0 0 l 900 0 900 150 0 150'
    title=r'{\an5\pos(540,608)\fnArial\fs58\b1\i1\bord3\shad0\1c&HFFFFFF&\3c&H101010&\fad(100,180)}'+text
    with path.open('a',encoding='utf-8') as output:
        output.write(f'\nDialogue: 3,0:00:00.00,{asstime(stop)},Main,,0,0,0,,{box}')
        output.write(f'\nDialogue: 4,0:00:00.00,{asstime(stop)},Main,,0,0,0,,{title}')


def thumbnail(source,path,title,at,fonts):
    """Plain preview frame only. Custom artwork is made outside the app."""
    run(['-ss',at,'-i',source,'-frames:v','1','-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2','-threads','1',path])


_whisper=None
def align_script(words,script):
    """Keep the known TTS wording; borrow ASR timing instead of ASR spelling."""
    target=script.split()
    if not words or not target:raise ValueError('Não foi possível alinhar a narração ao roteiro. Tente novamente ou desmarque as legendas.')
    def norm(value):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',value.lower()).encode('ascii','ignore').decode())
    source=[norm(w['text']) for w in words];desired=[norm(w) for w in target];aligned=[]
    for op,a,b,c,d in difflib.SequenceMatcher(None,source,desired,autojunk=False).get_opcodes():
        if op=='delete':continue
        if op=='equal':
            aligned.extend({'text':target[j],'start':float(words[a+j-c]['start']),'end':float(words[a+j-c]['end'])} for j in range(c,d));continue
        start=float(words[a]['start']) if a<len(words) else float(words[-1]['end'])
        end=float(words[b-1]['end']) if b>a else (float(words[a]['start']) if a<len(words) else start)
        if op=='insert':
            start=float(words[a-1]['end']) if a else 0
            end=max(start,end)
        total=sum(max(1,len(t)) for t in target[c:d]);cursor=start
        for text in target[c:d]:
            stop=cursor+(end-start)*max(1,len(text))/total
            aligned.append({'text':text,'start':cursor,'end':stop});cursor=stop
    result=[]
    for index in range(0,len(aligned),4):
        group=aligned[index:index+4];start=group[0]['start'];end=max(start+.02,group[-1]['end'])
        result.append({'start':start,'end':end,'text':' '.join(w['text'] for w in group)})
    return result

def caption_segments(audio,folder,models,translate,script=''):
    from asr_runtime import use_model
    with use_model(models) as model:
        return _caption_segments_with_model(model,audio,folder,models,translate,script)

def _caption_segments_with_model(model,audio,folder,models,translate,script=''):
    segments,info=model.transcribe(str(audio),beam_size=3,vad_filter=True,word_timestamps=True,**({'language':'pt','initial_prompt':script[:500]} if script else {}))
    if script:
        words=[{'start':w.start,'end':w.end,'text':w.word.strip()} for seg in segments for w in (seg.words or [])]
        return align_script(words,script)
    result=[]
    for seg in segments:
        text=seg.text.strip()
        if not text:continue
        if translate and info.language=='en':
            import local_translation
            local=local_translation.translate(text,'en','pt')
            if local is None:raise ValueError('Instale a tradução local inglês → português ou desmarque a tradução das legendas.')
            result.append({'start':float(seg.start),'end':float(seg.end),'text':local})
        elif seg.words:
            for i in range(0,len(seg.words),4):
                group=seg.words[i:i+4];result.append({'start':float(group[0].start),'end':float(group[-1].end),'text':' '.join(w.word.strip() for w in group)})
        else:result.append({'start':float(seg.start),'end':float(seg.end),'text':text})
    return result

def render(item,source,folder,shared,progress):
    if item.get('duration_profile')=='tiktok_gameplay_61plus_v1':
        from shorts_policy import require_duration
        info=probe(source)
        require_duration(min(float(item.get('end') or info['duration']),info['duration'])-float(item.get('start') or 0))
    info=probe(source);start=float(item.get('start') or 0);end=float(item.get('end') or info['duration'])
    if not 0<=start<end<=info['duration']+.1:raise ValueError('O intervalo do corte não está dentro do vídeo de origem.')
    duration=end-start;clip=folder/'clip.m4a'
    progress('Preparando o intervalo escolhido…',10)
    # This intermediate is used only for speech recognition. The final picture
    # is rendered directly from source below, so encoding video here is wasted.
    if info['audio']:
        run(['-ss',start,'-i',source,'-t',duration,'-vn','-map','0:a:0','-c:a','aac','-b:a','96k',clip])
    audio=clip;voice='original' if item.get('preserve_voice',item.get('voice','original')=='original') else item.get('voice','original')
    if voice!='original':
        if not item.get('script','').strip():raise ValueError('Escreva o roteiro original para gerar a narração.')
        if voice==AUTHORIAL_VOICE:
            audio=folder/'narration.mp3'
            progress('Gerando narração em português…',30)
            narrate_authorial(item['script'],audio)
        else:
            import kokoro_voice

            audio=folder/'narration.wav';progress('Gerando sua narração local…',30)
            kokoro_voice.generate(item['script'],audio,voice)
        with av.open(str(audio)) as c:duration=float(c.duration/av.time_base)
    segments=[]
    if item.get('captions') and not item.get('source_has_captions',False):
        if voice=='original' and not info['audio']:raise ValueError('O vídeo não tem áudio para criar legendas. Desmarque legendas ou escolha narração.')
        progress('Reconhecendo a fala e preparando legendas…',50)
        cached=item.get('episode_captions') if voice=='original' and not item.get('translate_captions') else None
        if cached and cached['start']==start and cached['end']==end and cached['source_file']==item.get('source_file'):
            segments=cached['segments']
        else:
            segments=caption_segments(audio,folder,shared/'data/models',item.get('translate_captions',False),item.get('script','') if voice!='original' else '')
    width,height=(1080,1920) if item['format']=='short' else (1920,1080)
    filters=visual_filter(info,width,height,item.get('framing','fit'),float(item.get('zoom',1)),item.get('webcam_region'))+f',tpad=stop_mode=clone:stop_duration={duration:.3f}'
    hud_applied=False
    if segments or item.get('loot_marks'):
        if segments and item.get('caption_panel'):filters+=f',drawbox=x=0:y=ih*0.76:w=iw:h=ih*0.14:color=0x11121d:t=fill'
        subtitle=folder/'captions.ass';make_ass(subtitle,segments,width,height,item.get('caption_font','Montserrat'),item.get('caption_color','cyan'),preset=item.get('editing_profile','spanka_motion_v1'))
        from loot_hud import append_hud
        hud_applied=append_hud(subtitle,item,duration,width,height,asstime)
        escaped=subtitle.resolve().as_posix().replace(':','\\:').replace("'","\\'")
        escaped_fonts=(shared/'fonts').resolve().as_posix().replace(':','\\:').replace("'","\\'")
        filters+=f",ass=filename='{escaped}':fontsdir='{escaped_fonts}'"
    # Export picture directly from the source; the analysis clip must not add a second lossy generation.
    inputs=['-ss',start,'-i',source];maps=['-map','0:v:0','-map','0:a?']
    if voice!='original':inputs+=['-i',audio];maps=['-map','0:v:0','-map','1:a:0']
    if item.get('background_music_path'):
        music_index=2 if voice!='original' else 1
        inputs+=['-stream_loop','-1','-i',item['background_music_path']]
        music=f'[{music_index}:a]volume=-24dB,afade=t=in:d=0.4,afade=t=out:st={max(0,duration-.8)}:d=0.8[m]'
        if voice!='original' or info['audio']:
            speech='1:a' if voice!='original' else '0:a'
            # Keep the original audio intact and lower the bed around audible
            # gameplay/voice. This is amplitude ducking, not speech recognition.
            music+=ducked_music_mix(speech)
            maps=['-filter_complex',music,'-map','0:v:0','-map','[mix]']
        else:
            maps=['-filter_complex',music,'-map','0:v:0','-map','[m]']
    output=folder/'output.mp4';progress('Exportando a prévia para revisão…',72)
    use_nvenc=os.getenv('CREATOR_VIDEO_ENCODER')!='libx264' and nvenc_available()
    encoding=(['-c:v','h264_nvenc','-preset','p3','-rc','vbr','-cq','18','-b:v','0']
              if use_nvenc
              else ['-c:v','libx264','-preset','veryfast','-crf','17'])
    def encode_progress(seconds):progress('Exportando a prévia para revisão…',min(85,72+int(13*seconds/duration)))
    try:run([*inputs,'-vf',filters,*maps,'-t',duration,*encoding,'-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',output],on_progress=encode_progress)
    except ValueError:
        if not use_nvenc:raise
        progress('Acelerador indisponível. Exportando pelo modo de compatibilidade…',73)
        run([*inputs,'-vf',filters,*maps,'-t',duration,'-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',output],on_progress=encode_progress)
    effects_report={'profile':item.get('editing_profile','spanka_motion_v1'),'events':[],'original_audio_preserved':True,
                    'baked_captions_preserved':bool(item.get('source_has_captions',False)),'loot_hud':hud_applied}
    if effects_report['profile']=='spanka_motion_v1' and probe(output)['audio']:
        from editing_effects import event_plan,sound_track
        cues=event_plan(item,duration,segments)
        if cues:
            progress('Aplicando efeitos sonoros locais e conferindo a prévia…',88)
            sound=folder/'editing-effects.wav';sound_track(sound,duration,cues)
            candidate=folder/'output-effects.mp4'
            # Original mix remains dry. Only added cues are ducked around it.
            graph=('[0:a]asplit=2[dry][key];[1:a][key]sidechaincompress='
                   'threshold=0.02:ratio=10:attack=5:release=180[fx];'
                   '[dry][fx]amix=inputs=2:duration=first:normalize=0,'
                   'alimiter=limit=0.97:level=0[mix]')
            run(['-i',output,'-i',sound,'-filter_complex',graph,'-map','0:v:0','-map','[mix]',
                 '-c:v','copy','-c:a','aac','-b:a','192k','-t',duration,'-movflags','+faststart',candidate])
            checked=quality_report(candidate,duration,width,height)
            if not checked['technical_pass']:raise ValueError('A prévia com efeitos não passou na validação; export anterior preservado.')
            candidate.replace(output)
            effects_report['events']=cues
            effects_report['sound_origin']='locally_synthesized_original'
    (folder/'editing-effects.json').write_text(json.dumps(effects_report,ensure_ascii=False,indent=2),encoding='utf-8')
    # Preserve the user's chosen cover across edits; generate only on request.
    clip.unlink(missing_ok=True)
    return {'output':'output.mp4','duration':duration,'output_digest':digest(output),'channel_outro_applied':False,'channel_outro_seconds':0,'caption_file':'captions.srt' if segments else None,'progress':100}
