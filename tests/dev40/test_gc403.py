import gc,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'overlay'))
from dev40_visual.gc_diag import GCTrace

class Tests(unittest.TestCase):
    def test_prepare_opt_in(self):
        before=gc.get_threshold();trace=GCTrace()
        try:
            p=trace.prepare(False);self.assertTrue(p['enabled']);self.assertEqual(p['freeze_count_before'],p['freeze_count_after']);self.assertEqual(gc.get_threshold(),before)
            with self.assertRaises(RuntimeError):trace.prepare()
        finally:gc.callbacks.remove(trace.callback)
    def test_freeze_keeps_new_cycles_collectible(self):
        if gc.get_freeze_count():self.skipTest('external permanent generation')
        trace=GCTrace();retained=[[] for _ in range(5000)];before=gc.get_threshold()
        try:
            p=trace.prepare(True);self.assertTrue(gc.isenabled());self.assertGreaterEqual(p['freeze_count_after'],len(retained));self.assertEqual(gc.get_threshold(),before)
            seq=trace.total;a=[];a.append(a);del a
            self.assertGreaterEqual(gc.collect(2),1);r=trace.since(seq);self.assertGreaterEqual(r['collections'],1);self.assertGreaterEqual(r['events'][-1]['collected'],1);self.assertGreaterEqual(r['events'][-1]['wall_ms'],0)
        finally:
            gc.callbacks.remove(trace.callback);gc.unfreeze();gc.collect()
    def test_trace_bounded(self):
        trace=GCTrace();trace.prepare(False)
        try:
            for _ in range(140):gc.collect(0)
            self.assertLessEqual(len(trace.events),128);self.assertTrue(trace.since(0)['truncated'])
        finally:gc.callbacks.remove(trace.callback)
if __name__=='__main__':unittest.main(verbosity=2)
