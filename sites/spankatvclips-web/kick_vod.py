"""Fallback for public KICK VODs when the generic extractor reports not found."""
import re,requests
from urllib.parse import urljoin,urlsplit

def info(url):
    match=re.fullmatch(r'https://kick\.com/[A-Za-z0-9_-]+/videos/([a-f0-9-]{36})',url)
    if not match:raise ValueError('VOD KICK inválido.')
    response=requests.get('https://kick.com/api/v1/video/'+match[1],timeout=20)
    if response.status_code in (404,405):
        channel=urlsplit(url).path.split('/')[1]
        listing=requests.get('https://kick.com/api/v2/channels/'+channel+'/videos',timeout=25)
        listing.raise_for_status();rows=listing.json()
        if isinstance(rows,dict):rows=rows.get('data',[])
        doc=next((row for row in rows if (row.get('video') or {}).get('uuid')==match[1]),{})
    else:
        response.raise_for_status();doc=response.json()
    source=doc.get('source')
    if not source or urlsplit(source).scheme!='https':raise ValueError('A KICK ainda não disponibilizou a gravação deste VOD.')
    playlist=requests.get(source,timeout=25);playlist.raise_for_status();lines=playlist.text.splitlines();variants=[]
    for index,line in enumerate(lines):
        if line.startswith('#EXT-X-STREAM-INF:') and index+1<len(lines):
            res=re.search(r'RESOLUTION=(\d+)x(\d+)',line);band=re.search(r'BANDWIDTH=(\d+)',line)
            variants.append({'url':urljoin(playlist.url,lines[index+1].strip()),'height':int(res[2]) if res else 0,'tbr':int(band[1]) if band else 0,'vcodec':'h264','acodec':'aac','ext':'mp4'})
    if not variants:variants=[{'url':source,'vcodec':'h264','acodec':'aac','ext':'mp4'}]
    return {'id':match[1],'formats':variants,'http_headers':{},'webpage_url':url}
