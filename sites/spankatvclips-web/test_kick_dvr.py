import unittest
from unittest.mock import Mock,patch
from datetime import datetime,timezone
import kick_dvr,kick_live

class DvrTests(unittest.TestCase):
 def response(self,doc=None,text='',url='https://stream.kick.com/master.m3u8'):
  r=Mock();r.json.return_value=doc;r.text=text;r.url=url;return r
 def test_full_dvr_and_click_time_for_all_buttons(self):
  master='#EXTM3U\n#EXT-X-STREAM-INF:RESOLUTION=640x360,FRAME-RATE=30,BANDWIDTH=100\nlow.m3u8\n#EXT-X-STREAM-INF:RESOLUTION=1920x1080,FRAME-RATE=60,BANDWIDTH=900\nhigh.m3u8'
  text='#EXTM3U\n#EXT-X-PROGRAM-DATE-TIME:2026-12-01T12:00:00Z\n'+('#EXTINF:2,\na.ts\n'*200)
  origin=datetime(2026,12,1,12,tzinfo=timezone.utc).timestamp()
  for seconds in kick_live.ALLOWED:
   with self.subTest(seconds=seconds),patch('kick_dvr.requests.get',side_effect=[self.response({'livestream':{'id':7,'vod_id':'01a23239-c300-7093-a5d8-30d80fee5e8d'}}),self.response(text=master),self.response(text=text)]),patch('kick_dvr.requests.post',return_value=self.response({'playback_url':{'dvr':'https://stream.kick.com/master.m3u8'}})):
    info,start,meta=kick_dvr.snapshot(seconds,origin+350,7)
    self.assertEqual(start+seconds,350);self.assertEqual(meta['height'],1080);self.assertEqual(meta['fps'],60);self.assertEqual(meta['source'],'kick-dvr')
 def test_never_uses_another_broadcast(self):
  with patch('kick_dvr.requests.get',return_value=self.response({'livestream':{'id':8}})),self.assertRaisesRegex(ValueError,'mudou'):
   kick_dvr.snapshot(180,1000,7)
 def test_short_live_player_routes_to_dvr(self):
  master='#EXTM3U\n#EXT-X-STREAM-INF:RESOLUTION=1920x1080\nhigh.m3u8'
  short='#EXTM3U\n'+('#EXTINF:2,\na.ts\n'*14)
  with patch('kick_live.requests.get',side_effect=[self.response({'livestream':{'id':7},'playback_url':'https://stream.kick.com/master.m3u8'}),self.response(text=master),self.response(text=short)]),patch('kick_dvr.snapshot',return_value=('info',10,{})) as dvr:
   self.assertEqual(kick_live.snapshot(180),('info',10,{}));self.assertEqual(dvr.call_args.args[0],180);self.assertEqual(dvr.call_args.args[2],7)

if __name__=='__main__':unittest.main()
