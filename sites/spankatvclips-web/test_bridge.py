from pathlib import Path
import sys,tempfile,unittest,hashlib
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'studio/creator'),str(ROOT/'studio/processor')]
from creator_bridge import Bridge
from store import Store
class BridgeTests(unittest.TestCase):
 def test_explicit_private_upload_and_duplicate_guard(self):
  with tempfile.TemporaryDirectory() as tmp:
   data=Path(tmp);(data/'output.mp4').write_bytes(b'test artifact');db=Store(data/'creator.sqlite3')
   item=db.add('item',title='Teste',description='',state='review',output='output.mp4',thumbnail=None,output_digest=hashlib.sha256(b'test artifact').hexdigest())
   class Journal:
    def list(self):return [{'id':'job','creator_id':item['id']}]
   class Auth:
    def verify(self,*a):pass
    def authorized(self,*a):return {'info':{'id':'channel'},'access_token':'TEST'}
   class Engine:journal=Journal();auth=Auth()
   class Pool:
    def submit(self,fn):fn()
   bridge=Bridge(Engine(),Pool(),data)
   body={'id':'job','action':'send','account_id':'channel','reviewed':True,'consent':True,'privacy':'public'}
   with patch('creator_bridge.publish_youtube') as upload,patch('creator_bridge.youtube_status',side_effect=ValueError('TEST-OFFLINE')):
    with self.assertRaises(ValueError):bridge.action({**body,'reviewed':False})
    self.assertEqual(upload.call_count,0)
    def posted(account,item,path,thumbnail,privacy,receipt):
     self.assertEqual(privacy,'private');receipt(state='uploaded',remote_id='TEST-ID',actual_privacy='private')
    upload.side_effect=posted
    self.assertEqual(bridge.action(body)['privacy'],'private');self.assertEqual(upload.call_count,1)
    with self.assertRaises(ValueError):bridge.action(body)
    self.assertEqual(upload.call_count,1)
class BannerFailureTests(unittest.TestCase):
 def test_banner_failure_before_renderer_catch_restores_preview(self):
  from concurrent.futures import ThreadPoolExecutor
  from types import SimpleNamespace
  with tempfile.TemporaryDirectory() as tmp:
   data=Path(tmp);source=data/'output.mp4';source.write_bytes(b'preserved')
   db=Store(data/'creator.sqlite3');item=db.add('item',title='Teste',state='review',output='output.mp4')
   class Journal:
    state='ready'
    def list(self):return [{'id':'job','state':self.state,'creator_id':item['id']}]
    def update(self,ident,state,**values):self.state=state;self.values=values
   journal=Journal();engine=SimpleNamespace(journal=journal)
   with ThreadPoolExecutor(max_workers=1) as pool:
    bridge=Bridge(engine,pool,data)
    with patch('final_banner.prepare',return_value=(item,source)),patch('final_banner.render',side_effect=TypeError('old worker')):
     bridge.action({'id':'job','action':'banner'})
   self.assertEqual(journal.state,'ready');self.assertTrue(source.exists())
   self.assertEqual(journal.values['failure_type'],'TypeError')
if __name__=='__main__':unittest.main()
