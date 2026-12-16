"""Unified advisory entry point. Exact CPU first; optional retrieval proof route.
No FTReady hooks, no production authorization, no model-derived conditions.
"""
from .compiler298 import Compiler
from .hybrid298 import Hybrid
from .generalized295 import evaluate as legacy
from fullbook.compiler.universal_knowledge import knowledge
from fullbook.compiler.universal_reasoner import Engine
from .ontology295 import Catalogue
from .audit296 import repair
from fullbook.bridge import blocks

class Planner:
    def __init__(self,cards):
        self.compiler=Compiler();self.hybrid=Hybrid(cards)
        # Normalize pinned, reviewed source at startup, not on each request.
        # This fixture binding is ONLY for static normalization; no request proof uses it.
        kb,_=repair(knowledge(),{'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()});self.engine=Engine(kb);self.catalogue=Catalogue(kb)
    def evaluate(self,raw,binding,*,retrieval=False,dense_fn=None,bge_fn=None,budget_ms=200):
        import time
        t=time.monotonic()
        try:
            claims,kind,negative,query=self.compiler.compile(raw)
        except (ValueError,TypeError,KeyError,AttributeError):
            # Legacy engine must use caller binding, never the audit all-block binding.
            try:
                r=legacy(raw,binding,self.engine,self.catalogue,max(0,budget_ms/1000-(time.monotonic()-t)))
                r['route']='legacy_generalized';r['automatic_answer_allowed']=False
            except Exception as e:r={'candidate':None,'reason':'legacy failure: '+type(e).__name__,'automatic_answer_allowed':False}
        else:
            try:
                nav=self.hybrid.retrieve(query,dense_fn,bge_fn) if retrieval else None
                r=self.compiler.bridge.plan(claims,binding,nav['pool'] if nav else None,kind,negative,budget_ms-(time.monotonic()-t)*1000)
                if nav:r['navigation']=nav
            except Exception as e:r={'candidate':None,'reason':'navigation failed: '+type(e).__name__,'automatic_answer_allowed':False}
        r['latency_ms']=(time.monotonic()-t)*1000
        if r['latency_ms']>=budget_ms:r.update(candidate=None,reason='budget')
        return r
