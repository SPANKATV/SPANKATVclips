"""Exercise the real HTTP handler against an isolated queue and KICK stub."""
import ast,json,math,html,re,secrets,sys,tempfile,threading,time,unittest,uuid
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from types import SimpleNamespace
from unittest.mock import Mock,patch
from clip_core import Journal
import kick_live

class CaptureHTTP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name)
        self.queue=Journal(root/'queue.sqlite',recover=False)
        self.pool=Mock();self.snapshot=Mock(side_effect=lambda n:({},200-n,{'live_id':'live','clicked_at':time.time(),'height':1080}))
        self.stub=SimpleNamespace(ALLOWED=kick_live.ALLOWED,snapshot=self.snapshot)
        self.patch=patch.dict(sys.modules,{'kick_live':self.stub});self.patch.start()
        tree=ast.parse(Path(__file__).with_name('server.py').read_text(encoding='utf-8'))
        handler=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Handler')
        self.env=dict(SimpleHTTPRequestHandler=SimpleHTTPRequestHandler,Path=Path,ROOT=root,
            json=json,re=re,math=math,html=html,time=time,urlparse=urlparse,parse_qs=parse_qs,
            TOKEN='test-token',PORT=0,ENGINE=SimpleNamespace(journal=self.queue),POOL=self.pool,
            OVERLAY=Mock(),BRIDGE=SimpleNamespace(describe=lambda j:{}),produce_kick_live=Mock())
        exec(compile(ast.Module(body=[handler],type_ignores=[]),'server.py','exec'),self.env)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),self.env['Handler'])
        self.env['PORT']=self.server.server_port
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        self.worker=threading.Thread(target=self.server.serve_forever,daemon=True);self.worker.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.worker.join();self.patch.stop();self.tmp.cleanup()
    def post(self,route,body,token='test-token'):
        request=Request(self.base+route,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':self.base,'X-Spanka-Token':token})
        try:
            with urlopen(request,timeout=3) as r:return r.status,json.load(r)
        except HTTPError as exc:return exc.code,json.load(exc)
    def test_every_duration_and_duplicate(self):
        for seconds in kick_live.ALLOWED:
            request={'seconds':seconds,'requestId':str(uuid.uuid4())}
            status,doc=self.post('/api/kick/live',request)
            self.assertEqual(status,202,doc)
            job=next(j for j in self.queue.list() if j['id']==doc['id'])
            self.assertEqual(job['end']-job['start'],seconds)
            before=self.pool.submit.call_count
            self.assertEqual(self.post('/api/kick/live',request)[1]['id'],doc['id'])
            self.assertEqual(self.pool.submit.call_count,before)
            self.queue.update(doc['id'],'ready')
        self.assertEqual(len(self.queue.list()),12)
    def test_failed_request_is_preserved_and_can_be_dismissed(self):
        self.snapshot.side_effect=ValueError('VOD indisponível')
        status,doc=self.post('/api/kick/live',{'seconds':60,'requestId':str(uuid.uuid4())})
        self.assertEqual(status,400)
        job=self.queue.list()[0];self.assertEqual(job['state'],'error');self.assertEqual(job['seconds'],60)
        self.assertGreater(job['clicked_at'],0);self.assertEqual(job['message'],'VOD indisponível')
        self.assertEqual(self.post('/api/discard-request',{'id':doc['id']})[0],200)
        self.assertEqual(self.queue.list()[0]['state'],'recovered')
    def test_network_failure_preserves_request_and_safe_diagnostics(self):
        self.snapshot.side_effect=ConnectionError('secret playback URL must not be exposed')
        status,doc=self.post('/api/kick/live',{'seconds':180,'requestId':str(uuid.uuid4())})
        self.assertEqual(status,502)
        job=self.queue.list()[0]
        self.assertEqual(job['state'],'error');self.assertEqual(job['seconds'],180)
        self.assertEqual(job['failure_type'],'ConnectionError')
        self.assertGreater(job['clicked_at'],0)
        self.assertNotIn('secret playback',doc['error']);self.assertNotIn('secret playback',job['message'])
        self.pool.submit.assert_not_called()
    def test_invalid_or_unauthorized_requests_do_not_capture(self):
        for seconds in [0,20,181,'30']:
            self.assertEqual(self.post('/api/kick/live',{'seconds':seconds,'requestId':str(uuid.uuid4())})[0],400)
        self.assertEqual(self.post('/api/kick/live',{'seconds':30,'requestId':str(uuid.uuid4())},token='wrong')[0],403)
        self.snapshot.assert_not_called()
    def test_retry_requires_original_failed_kick_request(self):
        self.assertEqual(self.post('/api/kick/retry',{'id':'missing'})[0],400)
        ident=self.queue.reserve('unrelated',10,{'platform':'twitch','seconds':180,'clicked_at':time.time()})
        self.queue.update(ident,'error')
        self.assertEqual(self.post('/api/kick/retry',{'id':ident})[0],400)
        self.assertEqual(self.post('/api/kick/retry',{'id':ident},token='wrong')[0],403)
        self.pool.submit.assert_not_called()

if __name__=='__main__':unittest.main()
