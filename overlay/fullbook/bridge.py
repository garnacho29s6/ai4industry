"""Bounded, read-only shadow integration. No prompt mutation, label selection or GPU calls."""
import hashlib,json,re,time,unicodedata,os,math
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as F
from .formula_engine import run,qty
from .graph import execute, REQUIRED
from .knowledge_api import table_cell, fact_evidence, diagram_evidence
BASE=Path(__file__).parent
SOURCE_HASH='2444f815d5a2eb1c6835d25d1c4a2a804261f146bb38c9b7ff45f3d7a3dae627'

@lru_cache(maxsize=20)
def load(name):
    return json.loads((BASE/name).read_text(encoding='utf8'))

@lru_cache(maxsize=1)
def blocks():
    return {r['block_id']:r for r in map(json.loads,(BASE/'source_blocks.jsonl').read_text(encoding='utf8').splitlines())}

def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip().casefold()
def has(text,phrase):
    return bool(re.search(r'(?<!\w)'+re.escape(norm(phrase))+r'(?!\w)',text))

@lru_cache(maxsize=1)
def verify_bank():
    meta=load('handoff_provenance.json')
    if meta['source_pdf_sha256']!=SOURCE_HASH or load('coverage_report.json')['source_sha256']!=SOURCE_HASH:raise ValueError('source PDF identity mismatch')
    for name,digest in meta['files'].items():
        safe=Path(name).name==name or bool(re.fullmatch(r'evidence_pages/pdf_[0-9]+\.png',name))
        if not safe or not (BASE/name).resolve().is_relative_to(BASE.resolve()) or hashlib.sha256((BASE/name).read_bytes()).hexdigest()!=digest:raise ValueError('FullBook integrity: '+name)
    for name in ('formula_registry.json','formula_graph_plans.json','formula_inventory.json','table_inventory.json','fact_bank.json','rule_bank.json','diagram_inventory.json','protocol_bank.json'):
        data=load(name)
        if len({r['id'] for r in data})!=len(data) or any(r.get('automatic_answer_allowed') is not False for r in data):raise ValueError('FullBook policy: '+name)
        for r in data:
            if any(b not in blocks() for b in r.get('source',{}).get('block_ids',[])):raise ValueError('unknown source block')
    return {'files':len(meta['files']),'blocks':len(blocks()),'source_sha256':SOURCE_HASH}

@lru_cache(maxsize=2)
def runtime_binding(root):
    """Exact block-text/page comparison, exact manifest variant path/hash, no guessed IDs.
    Missing files are reported, not interpreted as matched. Never makes evidence authoritative.
    """
    root=Path(root).resolve(); mf=root/'release_manifest.json'
    manifest=json.loads(mf.read_text()) if mf.is_file() else {}
    paths=[p for p in manifest if p=='D1_draft/blocks.jsonl' or p.endswith('/D1_draft/blocks.jsonl')]
    if not paths:paths=[p for p in manifest if Path(p).name=='blocks.jsonl']
    matched=set();mismatch=set();remapped={};runtime_count=0
    if len(paths)==1:
        p=(root/paths[0]).resolve()
        if p.is_relative_to(root) and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==manifest[paths[0]]:
            rows=[json.loads(line) for line in p.read_text(encoding='utf8').splitlines() if line.strip()]
            runtime_count=len(rows);index={}; signatures={}
            def sig(row):
                if not isinstance(row.get('text'),str) or not isinstance(row.get('pdf_pages'),list) or not isinstance(row.get('heading_path'),list):return None
                return (row['text'],tuple(row['pdf_pages']),tuple(row['heading_path']))
            for row in rows:
                bid=row.get('id',row.get('block_id'))
                if not isinstance(bid,str):continue
                index.setdefault(bid,[]).append(row)
                key=sig(row)
                if key is not None:signatures.setdefault(key,[]).append(bid)
            old_signatures={}
            for bid,row in blocks().items():
                key=sig(row)
                if key is not None:old_signatures.setdefault(key,[]).append(bid)
            for bid,old in blocks().items():
                found=index.get(bid,[])
                if len(found)==1 and found[0].get('text')==old['text'] and found[0].get('pdf_pages')==old['pdf_pages']:
                    matched.add(bid);continue
                if found:mismatch.add(bid)
                key=sig(old)
                if key is not None and len(old_signatures[key])==1 and len(signatures.get(key,[]))==1:
                    new=signatures[key][0]
                    if len(index[new])==1:matched.add(bid);remapped[bid]=new
    assets=set(); conflicts=set();lookup={}
    for p,h in manifest.items():
        if '/D3/' in p or p.startswith('D3/'):lookup.setdefault('D3/'+p.split('D3/',1)[1],[]).append(h)
    for d in load('diagram_inventory.json'):
        for variant in d['source'].get('runtime_variants',[]):
            found=lookup.get(variant['path'],[])
            if len(found)==1 and found[0]==variant['sha256']:assets.add(d['id'])
            elif found:conflicts.add(d['id'])
    # Runtime check_runtime already verifies actual file hashes. This compares source identities only.
    return {'matched_blocks':frozenset(matched),'mismatched_blocks':frozenset(mismatch),'matched_assets':frozenset(assets-conflicts),'conflicting_assets':frozenset(conflicts),'runtime_block_count':runtime_count,'remapped_blocks':frozenset(remapped.items())}

def binding_summary(binding):return {k:len(v) if isinstance(v,frozenset) else v for k,v in binding.items()}

def source_state(source,binding):
    ids=set(source.get('block_ids',[])); aid=source.get('asset_id')
    if ids and ids<=binding['matched_blocks']:return 'runtime_block_match'
    if aid and aid in binding['matched_assets']:return 'runtime_asset_manifest_match'
    return 'handoff_only_unbound'

def evidence_lookup(stem,binding,limit=6):
    """Exact numbered references or entity+attribute conjunction. No automatic relevance verdict."""
    s=norm(stem); out=[]
    def add(kind,r):
        if len(out)>=limit:return
        source=r['source']; compact={k:v for k,v in source.items() if k in ('pdf_pages','block_ids','asset_id')};
        if len(compact.get('block_ids',[]))>12:compact['block_count']=len(compact['block_ids']);compact['block_ids']=compact['block_ids'][:12]
        out.append({'kind':kind,'candidate_id':r['id'],'source':compact,'binding':source_state(source,binding),'record_status':r['status'],'automatic_answer_allowed':False})
    for number in re.findall(r'\bbảng\s+(\d+\.\d+)\b',s):
        for r in load('table_inventory.json'):
            if r.get('number')==number:add('table',r)
    for number in re.findall(r'\bhình\s+(\d+\.\d+)\b',s):
        for r in load('diagram_inventory.json'):
            if r.get('number')==number:add('diagram',r)
    for r in load('fact_bank.json'):
        if has(s,r['entity']) and has(s,r['attribute']):add('fact',r)
    for r in load('rule_bank.json'):
        if len(r['subject'])>=5 and has(s,r['subject']):add('rule',r)
    for r in load('protocol_bank.json'):
        # Avoid false triggers for CAN/can, AS-i etc. Require exact casing from source for short terms.
        topic=r['topic']
        if len(topic)<=3:
            match=bool(re.search(r'(?<!\w)'+re.escape(topic)+r'(?!\w)',stem))
        else:match=has(s,topic)
        if match:add('protocol',r)
    return out

def record_evidence(kind,record_id):
    """Read-only exact ID lookup; callers must independently resolve conditions."""
    files={'formula':'formula_registry.json','graph':'formula_graph_plans.json','table':'table_inventory.json','fact':'fact_bank.json','rule':'rule_bank.json','diagram':'diagram_inventory.json','protocol':'protocol_bank.json'}
    if kind not in files:raise ValueError('unknown bank')
    records=[r for r in load(files[kind]) if r['id']==record_id]
    if len(records)!=1:raise ValueError('unknown record')
    import copy
    return copy.deepcopy(records[0])

# Cross-check native formula traces: map only forward relations and exact input sets.
# No new extraction from options, no assumption that a solver trace proves its applicability.
TRACE_MAP={
 'clock_rate':('bit_rate','rate',{'clock':('baud','Hz'),'per_tick':('bits_per_symbol','int')}),
 'rate_clock':('bit_rate','bit_rate',{'clock_frequency':('baud','Hz'),'bits_per_tick':('bits_per_symbol','int')}),
 'bit_period':('bit_time','period',{'rate':('rate','bit/s')}),
 'serialization':('frame_time','serialization',{'bits':('payload','bit'),'rate':('rate','bit/s')}),
 'propagation':('prop_delay','propagation',{'distance':('length','m'),'speed':('speed','m/s')}),
 'dielectric_factor':('velocity_factor','factor',{'epsilon':('epsilon','1')}),
 'ber':('ber','ber',{'error_bits':('errors','int'),'total_bits':('total_bits','int')}),
 'residual':('residual_error','residual',{'error_frames':('undetected_frames','int'),'total_frames':('total_frames','int')}),
 'mtbf':('mtbf','mtbf',{'frame_bits':('frame','bit'),'rate':('rate','bit/s'),'residual':('residual','1')}),
 'hamming_detect':('detectable_errors','detect',{'hd':('distance','int')}),
 'eth_padding':('ethernet_padding','padding',{'payload':('payload_bytes','int')}),
 'nyquist':('nyquist','capacity',{'bandwidth':('bandwidth','Hz'),'signal_levels':('levels','int')}),
 'shannon':('shannon','capacity',{'bandwidth':('bandwidth','Hz'),'snr_linear':('snr_linear','1')}),
 'data_efficiency':('efficiency','data_efficiency',{'payload_bits':('payload_bits','int'),'frame_bits':('frame_bits','int'),'bit_error_rate':('ber','1')}),
 'common_mode':('common_mode','common_mode_voltage',{'offset_voltage':('offset','V'),'noise_voltage':('noise','V'),'ground_difference':('ground_diff','V')}),
 'ethernet_efficiency':('ethernet_efficiency','ethernet_efficiency',{'contention_slots':('contention','1'),'bit_rate':('rate','bit/s'),'distance':('length','m'),'signal_speed':('speed','m/s'),'frame_bits':('frame','bit')}),
 'beb':('ethernet_backoff_max','max_backoff_slots',{'collision_count':('collisions','int')}),
}
# Additional v29 naming differs from v211; exact map selected by input set.
EXTRA=[('bit_period','bit_period','bit_time',{'bit_rate':('rate','bit/s'),'one_bit':('_one','int')}),
 ('serialization','transmission_time','frame_time',{'bit_count':('payload','bit'),'bit_rate':('rate','bit/s')}),
 ('propagation','propagation_time','prop_delay',{'distance':('length','m'),'signal_speed':('speed','m/s')}),
 ('propagation_approx','propagation_time','prop_delay',{'distance':('length','m'),'approx_signal_speed':('speed','m/s')}),
 ('velocity_factor','velocity_factor','velocity_factor',{'epsilon':('epsilon','1')}),
 ('mtbf','mtbf','mtbf',{'bit_count':('frame','bit'),'bit_rate':('rate','bit/s'),'residual_error_rate':('residual','1')})]

def compare_trace(trace):
    out=[]
    for item in trace[:24]:
        if not isinstance(item,dict) or item.get('inverse') or not isinstance(item.get('inputs'),dict):continue
        rid=item.get('record'); data=item['inputs'];target=item.get('target');specs=[]
        if rid in TRACE_MAP:specs.append(TRACE_MAP[rid])
        specs.extend((fid,t,m) for record,t,fid,m in EXTRA if record==rid)
        for fid,t,mapping in specs:
            if t!=target or set(mapping)!=set(data):continue
            try:
                typed={}
                for old,(new,unit) in mapping.items():
                    val=F(data[old]);
                    if unit=='int':
                        if val.denominator!=1:raise ValueError('fractional count')
                        if new=='_one':
                            if val!=1:raise ValueError('one bit constant')
                        else:typed[new]=int(val)
                    else:typed[new]=[val,unit]
                if fid=='frame_time':typed['overhead']=[0,'bit']
                reference=run(fid,typed);expected=F(item['value']); actual=reference['exact_fraction']
                agreement=(F(actual)==expected if actual is not None else math.isclose(float(expected),reference['value'],rel_tol=1e-10,abs_tol=1e-14))
                out.append({'candidate_id':fid,'required_slots':list(typed),'typed_inputs':typed,'slot_spans':None,'slot_origin':'native_derivation_not_raw_spans','source':reference['evidence'],'conditions':reference['conditions'],'result':reference['value'],'agreement':agreement,'automatic_answer_allowed':False})
            except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError) as exc:
                out.append({'candidate_id':fid,'reject_reason':type(exc).__name__,'automatic_answer_allowed':False})
            break
    return out

# Reuse production timing grammar rather than adding another duplicate timing router.
def timing_probe(q):
    if q.get('description') or q.get('question_type')!='single_choice':return None
    import timing_v2253 as t
    from canonical_v2253 import matching_text
    s=matching_text(q['question'])
    if len(s)>1000:return None
    matches=[(rule,m) for rule,p in t.PATTERNS if (m:=p.fullmatch(s))]
    if len(matches)!=1:return None
    rule,m=matches[0];d=m.groupdict();rate=t.typed(d['rate'],'rate')
    bits=t.g.quantity(d['bits'],'bits') if 'bits' in d else t.field_bits(d['fields'])
    if bits<=0 or rate<=0:raise ValueError('invalid frame')
    # Production grammar already consumed all fields and checked disjointness.
    args={'payload':[bits,'bit'],'overhead':[0,'bit'],'rate':[rate,'bit/s']}
    spans={k:list(m.span(k)) for k in d};fid='frame_time'
    if rule=='end_to_end':
        length=t.typed(d['distance'],'distance');speed=t.typed(d['speed'],'speed')
        if length<=0 or not 0<speed<=300000000:raise ValueError('invalid propagation domain')
        args.update(length=[length,'m'],speed=[speed,'m/s'],other_delay=[0,'s'])
        graph=execute('frame_plus_propagation',args,REQUIRED['frame_plus_propagation']);result=graph['outputs']['total_seconds'];fid='frame_plus_propagation';source=[r['evidence'] for r in graph['steps']]
    else:result=run(fid,args);source=result['evidence']
    return {'candidate_id':fid,'required_slots':list(args),'slot_spans':spans,'span_view':'canonical_matching_text','typed_inputs':args,'source':source,'conditions':result['conditions'],'result':result['value'],'exact_fraction':result['exact_fraction'],'automatic_answer_allowed':False}

def shadow(raw,baseline,binding):
    """Run after baseline inference so it cannot trigger the solver's 0.2s fallback gate."""
    start=time.perf_counter();report={'mode':'shadow','automatic_answer_allowed':False,'baseline_rule':(baseline.get('v29') or {}).get('rule'),'baseline_method':baseline.get('method'),'formula_checks':[],'evidence_candidates':[]}
    try:
        if not isinstance(raw,str) or len(raw)>4096:raise ValueError('input length outside shadow budget')
        from sample_parser import split_sample
        item=split_sample(raw)
        if item is None:raise ValueError('explicit layout needed for shadow extraction')
        kind,stem,opts=item
        q={'question':stem,'question_type':kind[1],'options':opts}
        report['formula_checks']=compare_trace((baseline.get('v29') or {}).get('derivation') or [])
        report['evidence_candidates']=evidence_lookup(stem,binding)
        extra=timing_probe(q)
        if extra:report['formula_checks'].append(extra)
        else:
            from .typed_routes import probe
            typed=probe(q)
            if typed:report['formula_checks'].append(typed)
        if not report['formula_checks'] and not report['evidence_candidates']:report['reject_reason']='no_supported_typed_route_or_exact_evidence_reference'
    except Exception as exc:report['reject_reason']=type(exc).__name__
    for check in report['formula_checks']:
        sources=check.get('source')
        if isinstance(sources,dict):check['binding']=source_state(sources,binding)
        elif isinstance(sources,list):check['binding']=[source_state(x,binding) for x in sources]
    report['latency_ms']=round((time.perf_counter()-start)*1000,3)
    return report
