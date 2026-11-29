import unittest
from unittest.mock import patch,Mock
import kick_vod
class Tests(unittest.TestCase):
 def test_public_fallback_preserves_variants(self):
  meta=Mock();meta.json.return_value={'source':'https://media.example/master.m3u8'}
  playlist=Mock();playlist.url='https://media.example/master.m3u8';playlist.text='#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1000,RESOLUTION=640x360\nlow.m3u8\n#EXT-X-STREAM-INF:BANDWIDTH=9000,RESOLUTION=1920x1080\nhigh.m3u8'
  with patch('kick_vod.requests.get',side_effect=[meta,playlist]):result=kick_vod.info('https://kick.com/spanka-tv/videos/c4600e46-6a2a-49ed-85a5-89e8bb3552f8')
  best=max(result['formats'],key=lambda f:f['height']);self.assertEqual(best['height'],1080);self.assertEqual(best['url'],'https://media.example/high.m3u8')
 def test_no_source_is_not_success(self):
  response=Mock();response.json.return_value={}
  with patch('kick_vod.requests.get',return_value=response),self.assertRaises(ValueError):kick_vod.info('https://kick.com/spanka-tv/videos/c4600e46-6a2a-49ed-85a5-89e8bb3552f8')
if __name__=='__main__':unittest.main()
