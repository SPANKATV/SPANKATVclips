"""Slice an HLS VOD playlist before FFmpeg, avoiding seeks across hours."""
from urllib.parse import urljoin,urlsplit
import re,math,subprocess,time

def remote(base,value):
    url=urljoin(base,value)
    parsed=urlsplit(url)
    if parsed.scheme not in ('http','https') or parsed.username or parsed.password:raise ValueError('Endereço de mídia inválido.')
    return url

def slice_playlist(text,url,start,duration):
    if '#EXTINF:' not in text:raise ValueError('A plataforma não forneceu uma lista de segmentos do VOD.')
    lines=text.splitlines();sequence=0;target=10;position=0.;selected=[];key=None;init=None;disc=0;first_disc=None;first_seq=None;first_start=None;length=None;pending=[];range_end=0;range_uri=None;byte_range=None
    for line in lines:
        line=line.strip()
        if line.startswith('#EXT-X-MEDIA-SEQUENCE:'):sequence=int(line.split(':',1)[1])
        elif line.startswith('#EXT-X-TARGETDURATION:'):target=int(line.split(':',1)[1])
        elif line.startswith('#EXT-X-BYTERANGE:'):
            match=re.fullmatch(r'#EXT-X-BYTERANGE:(\d+)(?:@(\d+))?',line)
            if not match:raise ValueError('Intervalo de bytes inválido no DVR.')
            byte_range=(int(match[1]),int(match[2]) if match[2] else None)
        elif line.startswith('#EXT-X-KEY:') or line.startswith('#EXT-X-MAP:'):
            line=re.sub(r'URI="([^"]+)"',lambda m:'URI="'+remote(url,m[1])+'"',line)
            if line.startswith('#EXT-X-KEY:'):key=line
            else:init=line
        elif line=='#EXT-X-DISCONTINUITY':disc+=1;pending.append(line)
        elif line.startswith('#EXT-X-BYTERANGE:'):raise ValueError('Este VOD usa segmentos por faixa; selecione outra qualidade.')
        elif line.startswith('#EXTINF:'):
            length=float(line.split(':',1)[1].split(',')[0])
            if not math.isfinite(length) or not 0<length<120:raise ValueError('Duração de segmento inválida.')
        elif line and not line.startswith('#') and length is not None:
            if byte_range:
                size,begin=byte_range
                if size<=0:raise ValueError('Intervalo de bytes vazio no DVR.')
                if begin is None:
                    if range_uri!=line:raise ValueError('O DVR omitiu o início do intervalo de bytes.')
                    begin=range_end
                pending.append(f'#EXT-X-BYTERANGE:{size}@{begin}');range_end=begin+size;range_uri=line
            if position+length>start and position<start+duration:
                if first_start is None:first_start=position;first_seq=sequence;first_disc=disc
                selected.append((key,init,pending.copy(),length,remote(url,line)))
            position+=length;sequence+=1;length=None;pending=[];byte_range=None
            if position>=start+duration:break
    if not selected or position<start+duration-.1:raise ValueError('O trecho ainda não está disponível na lista do VOD. Aguarde a Twitch atualizar a gravação.')
    output=['#EXTM3U','#EXT-X-VERSION:3',f'#EXT-X-TARGETDURATION:{target}',f'#EXT-X-MEDIA-SEQUENCE:{first_seq}',f'#EXT-X-DISCONTINUITY-SEQUENCE:{first_disc}','#EXT-X-PLAYLIST-TYPE:VOD'];last_key=None;last_init=None
    for key,init,pending,length,uri in selected:
        if key and key!=last_key:output.append(key);last_key=key
        if init and init!=last_init:output.append(init);last_init=init
        output.extend(pending);output.extend([f'#EXTINF:{length:.6f},',uri])
    output.append('#EXT-X-ENDLIST')
    return '\n'.join(output)+'\n',start-first_start,len(selected)

def fetch(info,target,start,duration,media,progress):
    import requests,vod_import
    video,audio=vod_import.streams(info)
    if audio or '.m3u8' not in video.get('url',''):
        vod_import.fetch_section(info,target,start,duration,media,lambda:None,timeout=180);return 0
    headers={**info.get('http_headers',{}),**video.get('http_headers',{})}
    snapshot=info.get('_playlist_snapshot')
    if snapshot:
        playlist_text,playlist_url=snapshot['text'],snapshot['url']
    else:
        response=requests.get(video['url'],headers=headers,timeout=25);response.raise_for_status()
        if len(response.content)>16*1024**2:raise ValueError('Lista do VOD maior que o esperado.')
        playlist_text,playlist_url=response.text,response.url
    playlist,offset,count=slice_playlist(playlist_text,playlist_url,start,duration)
    path=target.with_suffix('.m3u8');path.write_text(playlist,encoding='utf-8')
    progress(f'Obtendo somente {count} segmentos do trecho solicitado…')
    selection=target.with_suffix('.ts')
    try:
        if '#EXT-X-MAP:' in playlist or any(line.startswith('#EXT-X-KEY:') and 'METHOD=NONE' not in line for line in playlist.splitlines()):
            # Preserve encryption handling in FFmpeg; seek only after opening the sliced playlist.
            args=[media.imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-threads','2','-protocol_whitelist','file,http,https,tcp,tls,crypto','-allowed_extensions','ALL','-rw_timeout','20000000','-i',str(path),'-ss',str(offset),'-t',str(duration),'-map','0:v:0','-map','0:a:0?','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-c:a','aac','-movflags','+faststart',str(target)]
            result=subprocess.run(args,capture_output=True,timeout=240,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
            if result.returncode:raise ValueError('A Twitch não entregou os segmentos deste trecho.')
            media.probe(target);return 0
        urls=[];byte_range=None
        for line in playlist.splitlines():
            if line.startswith('#EXT-X-BYTERANGE:'):
                size,begin=map(int,line.split(':',1)[1].split('@'));byte_range=(begin,begin+size-1)
            elif line and not line.startswith('#'):
                urls.append((line,byte_range));byte_range=None
        total=0;deadline=time.monotonic()+180
        with requests.Session() as session,selection.open('wb') as output:
            for index,(url,byte_range) in enumerate(urls):
                progress(f'Obtendo segmento {index+1} de {len(urls)} do trecho…')
                request_headers=dict(headers)
                if byte_range:request_headers['Range']=f'bytes={byte_range[0]}-{byte_range[1]}'
                with session.get(url,headers=request_headers,stream=True,timeout=25) as segment:
                    segment.raise_for_status()
                    if byte_range and (segment.status_code!=206 or not segment.headers.get('Content-Range','').startswith(f'bytes {byte_range[0]}-{byte_range[1]}/')):
                        raise ValueError('A KICK não respeitou o intervalo solicitado; download interrompido para não baixar a live inteira.')
                    received=0
                    for chunk in segment.iter_content(512*1024):
                        if time.monotonic()>deadline:raise ValueError('A Twitch demorou para entregar o trecho.')
                        total+=len(chunk)
                        if total>256*1024**2:raise ValueError('Trecho excedeu 256 MB. Escolha um intervalo menor.')
                        received+=len(chunk)
                        if byte_range and received>byte_range[1]-byte_range[0]+1:raise ValueError('A KICK retornou bytes além do trecho pedido.')
                        output.write(chunk)
                    if byte_range and received!=byte_range[1]-byte_range[0]+1:raise ValueError('A KICK entregou um segmento incompleto.')
        progress('Preparando o trecho original sem recodificar a imagem…')
        media.run(['-fflags','+genpts','-i',selection,'-map','0:v:0','-map','0:a:0?','-c','copy','-avoid_negative_ts','make_zero','-movflags','+faststart',target])
        probe=media.probe(target)
        if probe['duration']<offset+duration-1:raise ValueError('Os segmentos retornados não cobrem todo o intervalo pedido.')
        return offset
    except subprocess.TimeoutExpired:raise ValueError('A leitura do trecho demorou demais. Tente novamente mais tarde.') from None
    finally:
        path.unlink(missing_ok=True);selection.unlink(missing_ok=True)
