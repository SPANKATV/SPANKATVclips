"""Snapshot the current public KICK live edge; fetch only the selected interval."""
import re,requests,time
from urllib.parse import urljoin
ALLOWED=tuple(range(15,181,15))
def snapshot(seconds):
    if type(seconds) not in (int,float) or seconds not in ALLOWED:raise ValueError('Escolha um dos botões de 15 a 180 segundos.')
    clicked_at=time.time()
    response=requests.get('https://kick.com/api/v1/channels/spanka-tv',timeout=20);response.raise_for_status();channel=response.json()
    live=channel.get('livestream')
    if not live:raise ValueError('O canal spanka-tv está offline na KICK. Nenhum corte foi criado.')
    playback=channel.get('playback_url')
    if not playback or not playback.startswith('https://'):raise ValueError('A KICK não entregou o player ao vivo.')
    master=requests.get(playback,timeout=20);master.raise_for_status();lines=master.text.splitlines();variants=[]
    for i,line in enumerate(lines):
        if line.startswith('#EXT-X-STREAM-INF:') and i+1<len(lines):
            res=re.search(r'RESOLUTION=(\d+)x(\d+)',line);fps=re.search(r'FRAME-RATE=([0-9.]+)',line);band=re.search(r'BANDWIDTH=(\d+)',line)
            variants.append({'url':urljoin(master.url,lines[i+1]),'height':int(res[2]) if res else 0,'fps':float(fps[1]) if fps else 0,'tbr':int(band[1]) if band else 0,'vcodec':'h264','acodec':'aac'})
    video=max(variants,key=lambda v:(v['height'],v['fps'],v['tbr'])) if variants else {'url':playback,'vcodec':'h264','acodec':'aac'}
    playlist=requests.get(video['url'],timeout=20);playlist.raise_for_status()
    lengths=[float(n) for n in re.findall(r'#EXTINF:([0-9.]+)',playlist.text)];available=sum(lengths)
    # Snapshot includes only media available when clicked; never waits for future footage.
    if available+0.01<seconds:
        # The new KICK player exposes DVR through web.kick.com, not legacy VOD.source.
        import kick_dvr
        return kick_dvr.snapshot(seconds,clicked_at,live['id'])
    info={'formats':[video],'_playlist_snapshot':{'text':playlist.text,'url':playlist.url},'http_headers':{}}
    return info,available-seconds,{'live_id':str(live['id']),'height':video.get('height'),'fps':video.get('fps'),'clicked_at':clicked_at,'seconds':seconds}
