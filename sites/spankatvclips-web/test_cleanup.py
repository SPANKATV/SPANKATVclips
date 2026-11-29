from pathlib import Path
import tempfile,unittest
from types import SimpleNamespace
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'studio/creator'),str(ROOT/'studio/processor'),str(ROOT/'spankatvclips')]
from core import Journal
from store import Store
from clip_cleanup import reject_and_purge,archive_sent,remove_media
class CleanupTest(unittest.TestCase):
 def setup_clip(self,root):
  data=root/'data';db=Store(data/'creator.sqlite3');item=db.add('item',title='Teste',state='review',output='placeholder');folder=data/'items'/item['id'];folder.mkdir(parents=True);(folder/'source.mp4').write_bytes(b'original');(folder/'output.mp4').write_bytes(b'preview');item=db.update(item['id'],{'source_file':f'items/{item["id"]}/source.mp4','output':f'items/{item["id"]}/output.mp4'})
  journal=Journal(root/'jobs.sqlite');ident=journal.reserve('vod',10,{'creator_id':item['id']});journal.update(ident,'ready',output=str(folder/'output.mp4'));engine=SimpleNamespace(journal=journal,clips=root/'clips');work=engine.clips/ident;work.mkdir(parents=True);(work/'temp.ts').write_bytes(b'tmp');return data,db,item,folder,engine,journal.list()[0]
 def test_reject_erases_media_and_records(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);data,db,item,folder,engine,job=self.setup_clip(root);other=root/'untouched.txt';other.write_text('keep');reject_and_purge(engine,db,data,job,item);self.assertFalse(folder.exists());self.assertEqual(engine.journal.list(),[]);self.assertTrue(other.exists())
   with self.assertRaises(ValueError):db.get(item['id'])
 def test_sent_waits_for_processing_and_keeps_history(self):
  with tempfile.TemporaryDirectory() as d:
   data,db,item,folder,engine,job=self.setup_clip(Path(d));receipt={'state':'uploaded','remote_id':'TEST','actual_privacy':'private'}
   with self.assertRaises(ValueError):archive_sent(engine,db,data,job,item,receipt)
   self.assertTrue(folder.exists());db.approve(item['id'],1,'testdigest');db.reserve_post(item['id'],'youtube',1);db.update_post(item['id'],'youtube',**receipt,processing_status='succeeded');archive_sent(engine,db,data,job,db.get(item['id']),db.receipt(item['id'],'youtube'))
   self.assertFalse(folder.exists());self.assertEqual(db.receipt(item['id'],'youtube')['remote_id'],'TEST');self.assertTrue(db.receipt(item['id'],'youtube')['local_cleaned']);self.assertEqual(engine.journal.list()[0]['state'],'sent');self.assertIsNone(db.get(item['id'])['output'])
   with self.assertRaises(ValueError):db.reserve_post(item['id'],'youtube',1)
 def test_shared_source_is_preserved(self):
  with tempfile.TemporaryDirectory() as d:
   data,db,item,folder,engine,job=self.setup_clip(Path(d));db.add('item',title='Other',source_file=item['source_file'])
   with self.assertRaises(ValueError):remove_media(engine,db,data,job,item)
   self.assertTrue((folder/'source.mp4').exists())
if __name__=='__main__':unittest.main()
