"""Opt-in, single-process QA GC telemetry. No change to proof deadlines or scoring.
Freeze is only for the isolated model-resident trial, after warmup and before
requests; normal GC remains enabled for newly allocated objects. Process exits
at the end of the run. Never enable by default in a persistent service.
"""
import gc
import time
import threading
from collections import deque

class GCTrace:
    def __init__(self):
        self.events=deque(maxlen=128)
        self.starts={}
        self.total=0
        self.max_ms=0.0
        self.prepared=False
        self.callback=self._callback

    def _callback(self,phase,info):
        key=(threading.get_ident(),info['generation'])
        if phase=='start':
            self.starts[key]=(time.monotonic(),time.thread_time())
        elif phase=='stop':
            start=self.starts.pop(key,None)
            if start is not None:
                end=time.monotonic();ms=(end-start[0])*1000
                self.total+=1;self.max_ms=max(self.max_ms,ms)
                self.events.append({'seq':self.total,'thread':key[0],'generation':key[1],
                    'start_monotonic':start[0],'end_monotonic':end,'wall_ms':ms,
                    'thread_cpu_ms':(time.thread_time()-start[1])*1000,
                    'collected':info.get('collected',0),'uncollectable':info.get('uncollectable',0)})

    def prepare(self,freeze=False):
        if self.prepared:raise RuntimeError('GC QA already prepared')
        if not gc.isenabled():raise RuntimeError('GC unexpectedly disabled')
        gc.callbacks.append(self.callback)
        self.prepared=True
        before=gc.get_freeze_count();start=time.monotonic()
        # Outside all scored requests. Do not change thresholds or disable GC.
        collected=gc.collect(2)
        if freeze:gc.freeze()
        return {'freeze_requested':bool(freeze),'freeze_count_before':before,
                'freeze_count_after':gc.get_freeze_count(),'collected':collected,
                'preflight_ms':(time.monotonic()-start)*1000,**self.status()}

    def status(self):
        return {'enabled':gc.isenabled(),'thresholds':gc.get_threshold(),
                'freeze_count':gc.get_freeze_count(),'collections':self.total,
                'max_collection_ms':self.max_ms,'gc_stats':gc.get_stats(),
                'recent_events':list(self.events)}

    def since(self,seq):
        snapshot=tuple(self.events)
        total=self.total
        return {'collections':total-seq,'events':[e for e in snapshot if e['seq']>seq],
                'truncated':total-seq>len(snapshot)}
