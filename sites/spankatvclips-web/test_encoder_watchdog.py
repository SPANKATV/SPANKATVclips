import unittest,tempfile,subprocess
from pathlib import Path
from unittest.mock import patch,Mock
import spanka_media as media
class WatchdogTests(unittest.TestCase):
 def setUp(self):
  patcher=patch.object(media.imageio_ffmpeg,"get_ffmpeg_exe",return_value="ffmpeg");patcher.start();self.addCleanup(patcher.stop)
 def test_hung_nvenc_is_killed_and_temporarily_disabled(self):
  with tempfile.TemporaryDirectory() as tmp:
   process=Mock();process.communicate.side_effect=[subprocess.TimeoutExpired('ffmpeg',5),subprocess.TimeoutExpired('ffmpeg',5),('','')]
   with patch.object(media.subprocess,'Popen',return_value=process),patch('time.monotonic',side_effect=[0,61,122,123]):
    with self.assertRaisesRegex(ValueError,'Fonte preservada'):media.run(['-c:v','h264_nvenc',Path(tmp)/'output.mp4'])
   process.kill.assert_called_once();self.assertEqual(media._NVENC_DISABLED_UNTIL,423)
   with patch('time.monotonic',return_value=124):self.assertFalse(media.nvenc_available())
  media._NVENC_DISABLED_UNTIL=0
 def test_progress_is_reported_without_killing_active_encoder(self):
  with tempfile.TemporaryDirectory() as tmp:
   target=Path(tmp)/'output.mp4';target.write_bytes(b'frame');target.with_suffix('.encode-progress.txt').write_text('out_time_us=2500000\n')
   process=Mock();process.returncode=0;process.communicate.side_effect=[subprocess.TimeoutExpired('ffmpeg',5),('','')];seen=[]
   with patch.object(media.subprocess,'Popen',return_value=process),patch('time.monotonic',side_effect=[0,5]):media.run(['-c:v','libx264',target],on_progress=seen.append)
   self.assertEqual(seen,[2.5]);process.kill.assert_not_called()
if __name__=='__main__':unittest.main()
