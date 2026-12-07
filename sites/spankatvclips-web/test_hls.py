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
 def test_kick_byte_ranges_are_preserved_after_skipping(self):
  source='#EXTM3U\n#EXTINF:2,\n#EXT-X-BYTERANGE:100@0\n0.ts\n#EXTINF:2,\n#EXT-X-BYTERANGE:120\n0.ts\n#EXTINF:2,\n#EXT-X-BYTERANGE:140\n0.ts\n'
  text,offset,count=slice_playlist(source,'https://example.com/vod/index.m3u8',2,4)
  self.assertEqual((offset,count),(0,2));self.assertIn('#EXT-X-BYTERANGE:120@100',text);self.assertIn('#EXT-X-BYTERANGE:140@220',text);self.assertNotIn('100@0',text)
 def test_implicit_range_cannot_change_file(self):
  with self.assertRaises(ValueError):slice_playlist('#EXTM3U\n#EXTINF:2,\n#EXT-X-BYTERANGE:100\n0.ts','https://example.com/i.m3u8',0,2)
if __name__=='__main__':unittest.main()
