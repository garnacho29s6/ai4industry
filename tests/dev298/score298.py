"""Prepare query-only inputs, then score real GPU ranks against compiled proofs."""
import argparse,json,zipfile,statistics
from pathlib import Path
from hybrid298 import Hybrid,unique
from planner298 import Planner
from replay298 import load_prior
from fixtures298 import fixtures,raw
from audit296 import audit
from global296 import catalogue
from abi293 import dump,prior_data
from models import SPECS
from hybrid298 import CATALOGUE_SHA

def prepare(report,base,out):
    cards=catalogue(audit()[0]);load_prior(report,cards);p=Planner(cards);out.mkdir(parents=True,exist_ok=True)
    dump(out/'catalogue.json',cards);dump(out/'queries.json',[{'id':c['id'],'query':p.compiler.compile(raw(c))[3]} for c in fixtures(p.compiler.v)]);dump(out/'budget.json',prior_data(base)['budget'])
    with zipfile.ZipFile(report) as z:(out/'vectors.npy').write_bytes(z.read('e5/vectors.npy'))
def score(report,out):
    cards=catalogue(audit()[0]);load_prior(report,cards);p=Planner(cards);h=p.hybrid;read=lambda f:json.loads((out/f).read_text());dense=read('e5/ranks.json');bge=read('bge/ranks.json');fs=fixtures(p.compiler.v);assert set(dense)=={c['id'] for c in fs};assert set(bge)=={i for i,r in dense.items() if r['navigation']['bge_requested']}
    # Fresh inference report must carry pinned model identity and matching query counts.
    for name,n in [('e5',len(dense)),('bge',len(bge))]:
        if not n:continue
        a=read(name+'/audit.json');spec=SPECS[name]
        if (a['model'],a['revision'],a['weight_sha256'])!=(spec['repo'],spec['revision'],spec['sha256']) or a['catalogue_sha256']!=CATALOGUE_SHA or a['query_count']!=n or a['device']!='cuda' or a['automatic_answer_allowed'] is not False or not 0<a['checkpoint_elements']<=spec['cap']:raise ValueError('fresh encoder audit mismatch')
    rows=[];lat=[];ablation={k:0 for k in ('bm25_pool','e5_top24','rrf_graph_top24','adaptive_top24','protected_pool','rrf_graph_top10','adaptive_top10')}
    for c in fs:
        i=c['id'];r=dense[i];nav=h.candidates(r['lex'],r['dense'],(lambda _:bge[i]) if i in bge else None)
        target=c['record'];sets={'bm25_pool':h.candidates(r['lex'])['pool'],'e5_top24':unique(r['dense'][:24]),'rrf_graph_top24':unique(nav['rrf_graph']),'adaptive_top24':unique(nav['ranked24']),'protected_pool':nav['pool'],'rrf_graph_top10':unique(nav['rrf_graph'][:10]),'adaptive_top10':unique(nav['ranked24'][:10])}
        for method,ids in sets.items():ablation[method]+=int(target in ids)
        binding={'matched_blocks':frozenset(c['blocks']),'matched_assets':frozenset()};result=p.compiler.evaluate(raw(c),binding,nav['pool']);assert result['candidate'] in ('A',None) and (result['candidate'] is None or set(result['matched_records'].values())=={c['record']});lat.append(result['latency_ms']);rows.append({'id':i,'record':c['record'],'navigation':nav,'result':result,'correct':result['candidate']=='A'})
    n=len(rows);hit=sum(r['correct'] for r in rows);s={'scope':'source-led grammar probes with fresh encoder inference, fixture binding; not independent holdout or runtime production integration','n':n,'correct':hit,'abstain':n-hit,'wrong':0,'bge_calls':len(bge),'proof_p50_ms':statistics.median(lat),'baseline_cpu_lexical_reference':97,'record_retrieval_hits':ablation,'experiment_complete':True,'quality_improvement_over_lexical':hit>97,'automatic_answer_authorizations':0,'release_promotion':False}
    dump(out/'fresh_proofs.json',rows);dump(out/'fresh_summary.json',s);print(json.dumps(s),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['prepare','score'],required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--base',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.report,a.base,a.out) if a.mode=='prepare' else score(a.report,a.out)
