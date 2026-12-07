import tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'studio/creator'),str(ROOT/'studio/processor')]
import offline_cuts,media,cut_only

class OfflineTests(unittest.TestCase):
    def test_bounds_and_consecutive_cuts(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'game.mkv';source.touch()
            _,parts=offline_cuts.plan(source,10,300,2,lambda _: {'duration':700})
            self.assertEqual(parts,[(10,300),(310,300)])
            with self.assertRaises(ValueError):offline_cuts.plan(source,200,300,2,lambda _: {'duration':700})
    def test_real_local_cut_preserves_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'recording.mp4';clips=root/'clips';(clips/'test').mkdir(parents=True);data=root/'data';data.mkdir()
            media.run(['-f','lavfi','-i','testsrc2=size=160x90:rate=30','-f','lavfi','-i','sine=frequency=440','-t','18','-c:v','libx264','-preset','ultrafast','-c:a','aac',source])
            updates=[];engine=SimpleNamespace(clips=clips,journal=SimpleNamespace(update=lambda *a,**k:updates.append((a,k))))
            cut_only.ready_cut(engine,'test',source,1,15,data,preserve_source=True)
            self.assertTrue(source.is_file());self.assertEqual(updates[-1][0][1],'ready')
            self.assertAlmostEqual(media.probe(Path(updates[-1][1]['output']))['duration'],15,delta=.2)

if __name__=='__main__':unittest.main()
