import unittest
from hls_segment import slice_playlist
class HlsTest(unittest.TestCase):
 def playlist(self):return '#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXT-X-MEDIA-SEQUENCE:0\n'+''.join(f'#EXTINF:10,\n{i}.ts\n' for i in range(2000))+'#EXT-X-ENDLIST\n'
 def test_only_requested_segments(self):
  text,offset,count=slice_playlist(self.playlist(),'https://example.com/vod/index.m3u8',14847,90)
  self.assertEqual((offset,count),(7,10));self.assertIn('/1484.ts',text);self.assertIn('/1493.ts',text);self.assertNotIn('/0.ts',text)
 def test_incomplete_and_invalid(self):
  with self.assertRaises(ValueError):slice_playlist(self.playlist(),'https://example.com/i.m3u8',19990,30)
  with self.assertRaises(ValueError):slice_playlist('#EXTM3U\n#EXTINF:nan,\na.ts','https://example.com/i.m3u8',0,10)
if __name__=='__main__':unittest.main()
