import unittest
from unittest.mock import patch,Mock
import kick_live
class Tests(unittest.TestCase):
 def response(self,doc=None,text='',url='https://media.example/master.m3u8'):
  r=Mock();r.json.return_value=doc;r.text=text;r.url=url;return r
 def test_all_buttons_and_quality(self):
  master='#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=100,RESOLUTION=640x360\nlow.m3u8\n#EXT-X-STREAM-INF:BANDWIDTH=200,RESOLUTION=1920x1080\nhigh.m3u8'
  playlist='#EXTM3U\n'+''.join('#EXTINF:10,\na.ts\n' for _ in range(20))
  for seconds in kick_live.ALLOWED:
   with self.subTest(seconds=seconds),patch('kick_live.requests.get',side_effect=[self.response({'livestream':{'id':1},'playback_url':'https://media.example/master.m3u8'}),self.response(text=master),self.response(text=playlist)]):
    info,start,meta=kick_live.snapshot(seconds);self.assertEqual(start,200-seconds);self.assertEqual(meta['height'],1080);self.assertIn('_playlist_snapshot',info)
 def test_offline_never_creates(self):
  with patch('kick_live.requests.get',return_value=self.response({'livestream':None})),self.assertRaises(ValueError):kick_live.snapshot(30)
 def test_invalid_duration(self):
  for value in [20,0,181,True,'30']:
   with self.assertRaises(ValueError):kick_live.snapshot(value)
if __name__=='__main__':unittest.main()
