"""Resolve KICK's current public DVR through the same playback service as its player."""
import re, requests
from datetime import datetime
from urllib.parse import urljoin, urlsplit

def stamp(value):
    return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()

def snapshot(seconds, clicked_at, live_id):
    channel=requests.get('https://kick.com/api/v2/channels/spanka-tv/info',timeout=20)
    channel.raise_for_status();live=channel.json().get('livestream') or {}
    if str(live.get('id'))!=str(live_id):
        raise ValueError('A transmissão KICK mudou durante o pedido. Nenhum trecho de outra live foi usado.')
    video_id=live.get('vod_id','')
    if not re.fullmatch(r'[a-f0-9-]{36}',video_id):raise ValueError('A KICK não informou o identificador do DVR desta live.')
    playback=requests.post('https://web.kick.com/api/v1/stream/'+video_id+'/playback',json={
        'video_player':{'player':{'player_name':'web','player_version':'1.0','player_software':'IVS Player','player_software_version':'1.0'}},
        'video_session':{'page_type':'channel','player_remote_played':False,'enable_sampling':False,'url_path':'/spanka-tv','autoplay_behaviour':'auto','play_muted':True},
        'user_session':{'player_device_id':'unknown','non_personalised_ads':True}},timeout=25)
    playback.raise_for_status();source=(playback.json().get('playback_url') or {}).get('dvr')
    if not source or urlsplit(source).scheme!='https':raise ValueError('A KICK ainda não disponibilizou o DVR desta transmissão.')
    master=requests.get(source,timeout=25);master.raise_for_status();lines=master.text.splitlines();formats=[]
    for i,line in enumerate(lines):
        if line.startswith('#EXT-X-STREAM-INF:') and i+1<len(lines):
            res=re.search(r'RESOLUTION=(\d+)x(\d+)',line);fps=re.search(r'FRAME-RATE=([0-9.]+)',line);band=re.search(r'BANDWIDTH=(\d+)',line)
            formats.append({'url':urljoin(master.url,lines[i+1].strip()),'height':int(res[2]) if res else 0,'fps':float(fps[1]) if fps else 0,'tbr':int(band[1]) if band else 0,'vcodec':'h264','acodec':'aac','ext':'mp4'})
    if not formats:raise ValueError('A KICK não forneceu as qualidades do DVR.')
    video=max(formats,key=lambda f:(f['height'],f['fps'],f['tbr']))
    playlist=requests.get(video['url'],timeout=25);playlist.raise_for_status()
    dates=re.findall(r'^#EXT-X-PROGRAM-DATE-TIME:(.+)$',playlist.text,re.M)
    if not dates:raise ValueError('O DVR KICK veio sem horário dos segmentos; não é seguro localizar a jogada.')
    origin=stamp(dates[0].strip());available=sum(float(n) for n in re.findall(r'#EXTINF:([0-9.]+)',playlist.text))
    requested_end=clicked_at-origin
    # IVS publishes complete segments. At most one 10s segment may still be pending.
    lag=requested_end-available
    if lag>12:raise ValueError(f'O DVR KICK está {int(lag)}s atrás do pedido. O instante foi preservado para recuperação.')
    end=min(available,requested_end)
    if end<seconds:raise ValueError('A live KICK ainda não tem toda a duração solicitada.')
    info={'formats':[video],'_playlist_snapshot':{'text':playlist.text,'url':playlist.url},'http_headers':{}}
    return info,end-seconds,{'live_id':str(live_id),'height':video['height'],'fps':video['fps'],'clicked_at':clicked_at,'seconds':seconds,'source':'kick-dvr','lag_seconds':max(0,lag)}
