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
if __name__=='__main__':unittest.main()
