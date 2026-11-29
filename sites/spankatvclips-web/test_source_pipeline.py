from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
from clip_core import Engine,Journal
import media
class PreparedSourceTest(unittest.TestCase):
 def test_original_source_offset(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);engine=Engine(home=root);engine.journal=Journal(root/'queue.sqlite');ident=engine.journal.reserve('test',20,{});folder=root/ident;folder.mkdir();source=folder/'trecho.mp4'
   media.run(['-f','lavfi','-i','testsrc2=size=640x360:rate=30','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','4','-c:v','libx264','-preset','veryfast','-c:a','aac',source])
   engine.transcribe=lambda p:[{'text':'Teste do intervalo da gameplay.','start':0,'end':1}]
   try:
    with patch('clip_core.PROCESSOR',root/'processor'),patch('connections.publish_youtube',side_effect=AssertionError('Não enviar')) as upload:
     engine.process(ident,folder,0,1.5,None,False,prepared_source=source,source_start=1)
    result=engine.journal.list()[0];self.assertEqual(result['state'],'ready',result);self.assertEqual(upload.call_count,0)
    info=media.probe(Path(result['output']));self.assertAlmostEqual(info['duration'],1.5,delta=.1)
   finally:engine.pool.shutdown(wait=True)
if __name__=='__main__':unittest.main()
