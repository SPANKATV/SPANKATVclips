from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
from clip_core import Engine
from cut_only import ready_cut
from store import Store
import media
class OptionalEditTest(unittest.TestCase):
 def test_cut_then_optional_edit_same_item(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);engine=Engine(home=root/'home');ident=engine.journal.reserve('test',10,{});folder=engine.clips/ident;folder.mkdir();source=folder/'trecho.mp4';data=root/'processor/data/creator'
   media.run(['-f','lavfi','-i','testsrc2=size=640x360:rate=30','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','4','-c:v','libx264','-preset','veryfast','-c:a','aac',source])
   try:
    item=ready_cut(engine,ident,source,1,2,data);db=Store(data/'creator.sqlite3');cut=data/item.get('source_file','') if item.get('source_file') else Path(engine.journal.list()[0]['output'])
    self.assertEqual(media.probe(cut)['width'],640);self.assertFalse(db.get(item['id'])['captions'])
    engine.transcribe=lambda p:[{'text':'Teste de edição opcional.','start':0,'end':1.5}]
    with patch('clip_core.PROCESSOR',root/'processor'),patch('connections.publish_youtube',side_effect=AssertionError('Não enviar')) as upload:
     engine.process(ident,folder,0,2,None,False,prepared_source=cut,creator_item_id=item['id'])
    record=engine.journal.list()[0];self.assertEqual(record['state'],'ready',record);self.assertEqual(record['creator_id'],item['id']);self.assertTrue(cut.exists());self.assertEqual(len(db.list('item')),1);self.assertEqual(upload.call_count,0)
    self.assertEqual(media.probe(Path(record['output']))['height'],1920)
   finally:engine.pool.shutdown(wait=True)
if __name__=='__main__':unittest.main()
