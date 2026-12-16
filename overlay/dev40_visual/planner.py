"""Figure-scoped exact semantics; unknown never implies false. No image inference.
Only explicit references to the textbook figures, not arbitrary user images.
"""
import hashlib,json,re,time,unicodedata
from collections import defaultdict
from pathlib import Path
from types import MappingProxyType
from fullbook.bridge import SOURCE_HASH, blocks, load
from fullbook.compiler.constraints import State
from fullbook.compiler.matching import verify_options
from sample_parser import split_sample
from dev30_shadow.integration import canonical,raw_id
P=Path(__file__).resolve().parent
R=P.parent/'fullbook/v226/relationships.json'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split()).rstrip('.?')
# Textbook labels, not answer keys. English labels retained as a second exact spelling.
VN={'company management':'quản lý công ty','production management':'điều hành sản xuất','supervisory control':'điều khiển giám sát','control':'điều khiển','actuation':'chấp hành','bus topology examples':'các cấu trúc dạng bus','passive ring':'mạch vòng không tích cực','Application':'lớp ứng dụng','Presentation':'lớp biểu diễn dữ liệu','Session':'lớp kiểm soát nối','Transport':'lớp vận chuyển','Network':'lớp mạng','Data Link':'lớp liên kết dữ liệu','Physical':'lớp vật lý','deterministic access':'truy nhập tiền định','random access':'truy nhập ngẫu nhiên','centralized control':'kiểm soát tập trung','distributed control':'kiểm soát phân tán','Master':'trạm chủ','Slave':'trạm tớ','Master/Slave':'chủ/tớ','fixed slots 1..N':'các khe cố định 1 đến N','on-demand time':'khoảng theo yêu cầu','logic 0':'logic 0','logic 1':'logic 1','positive voltage':'điện áp dương','negative voltage':'điện áp âm','RS-485 driver':'bộ kích thích RS-485','two-wire bus':'bus hai dây','termination at both ends':'trở đầu cuối ở hai đầu','STP example':'mẫu STP','UTP example':'mẫu UTP','individual pair shielding':'lớp chắn riêng từng đôi dây','PE insulation':'lớp cách ly PE','Cu core':'dây dẫn lõi Cu','Cu outer conductor':'lớp dẫn ngoài Cu','PVC jacket':'vỏ bọc PVC','bus connector':'giắc cắm bus','transceiver':'bộ thu phát','isolation':'cách ly','processor':'vi xử lý','device interface':'giao diện với vi mạch thiết bị','dashed ASIC region':'vùng ASIC nét đứt','Repeater':'bộ lặp','Bridge':'cầu nối','Router':'router','Gateway':'gateway','Hub':'hub','Switch':'switch','SOF':'khởi đầu khung','Control Field':'trường điều khiển','CRC sequence':'chuỗi CRC','CRC delimiter':'bit phân cách CRC','ACK slot':'khe ACK','ACK delimiter':'bit phân cách ACK','EOF':'kết thúc khung','Arbitration Field':'trường phân xử','Data Field':'trường dữ liệu','MBP IEC 1158-2':'MBP (IEC 1158-2)'}
def aliases(s):return tuple(dict.fromkeys([str(s),VN.get(str(s),str(s))]))
def rendered_obj(r):
    x=r['object'];p=r['predicate']
    if p=='allowed_bit_lengths':return f'{x[0]} hoặc {x[1]} bit'
    if p=='bit_range':return f'{x[0]}–{x[1]} bit'
    if p=='bit_length':return f'{x} bit'
    return VN.get(str(x),str(x))
def prop(r,s=None,o=None):
    s=s or VN.get(r['subject'],r['subject']);o=o or rendered_obj(r);p=r['predicate']
    f={'hierarchy_above':f'{s} nằm ngay trên {o}', 'contains':f'{s} có chứa {o}', 'excludes':f'{s} không chứa {o}', 'becomes':f'{s} trở thành {o}', 'layer':f'{s} có lớp cao nhất được vẽ là lớp {o}', 'controls':f'{s} điều khiển {o}', 'precedes':f'{s} đứng trước {o}', 'passes_token_to':f'{s} chuyển token cho {o}', 'dominates':f'{s} lấn át {o}', 'polarity':f'{s} ứng với {o}', 'outer_to':f'{s} nằm ngay ngoài {o}', 'connected_to':f'{s} nối trực tiếp với {o}', 'forwards_from_port_2':f'{s} chuyển từ cổng 2 đến cổng {o}', 'layer_2':f'{s} có lớp 2 là {o}', 'layer_1':f'{s} có lớp 1 là {o}', 'bit_length':f'{s} có độ dài ghi là {o}', 'allowed_bit_lengths':f'{s} có các độ dài ghi là {o}', 'bit_range':f'{s} có khoảng độ dài ghi là {o}'}
    return f[p]
# For OSI named layers, distinguish layer number from device highest illustrated layer.
def proposition(r,s=None,o=None):
    if r['predicate']=='layer' and r['asset_id']=='fig_2_16':return f'{s or VN.get(r["subject"],r["subject"])} là lớp số {o or r["object"]}'
    return prop(r,s,o)

def stems(r):
    p=r['predicate'];a=r['asset_id'];s=VN.get(r['subject'],r['subject']);
    q={'bit_length':f'{s} có độ dài ghi là bao nhiêu bit','allowed_bit_lengths':f'{s} có các độ dài ghi là bao nhiêu','bit_range':f'{s} có khoảng độ dài ghi là bao nhiêu','layer':f'{s} là lớp số mấy' if a=='fig_2_16' else f'{s} có lớp cao nhất được vẽ là lớp số mấy','layer_1':f'{s} dùng gì ở lớp 1','layer_2':f'{s} dùng gì ở lớp 2','polarity':f'{s} ứng với cực tính nào'}
    return q.get(p)

def verified_asset_binding(root,binding,review=None):
    """One-time real file/hash check of a known included variant per figure.
    Does not infer identity from names alone or select VLM input resolution.
    """
    root=Path(root).resolve();review=review or json.loads((P/'review.json').read_text());manifest=json.loads((root/'release_manifest.json').read_text());by_path=defaultdict(list)
    for rel,h in manifest.items():
        if rel.startswith('D3/') or '/D3/' in rel:by_path['D3/'+rel.split('D3/',1)[1]].append((rel,h))
    good={};crops={}
    conflicts=set(binding.get('conflicting_assets',()))|set(binding.get('mismatched_assets',()))
    bound=set(binding.get('matched_assets',()))-conflicts
    for a,v in review['assets'].items():
        if a not in bound:continue
        for variant in sorted(v['variants'],key=lambda z:z['budget']):
            hits=by_path.get(variant['path'],[])
            if len(hits)!=1:continue
            rel,h=hits[0];f=(root/rel).resolve()
            if f.is_relative_to(root) and h==variant['sha256'] and f.is_file() and sha(f)==h:
                good[a]={'path':rel,'sha256':h,'budget':variant['budget']};break
    # A reviewed textbook crop is independent of D3 VLM inputs. A different
    # whole-figure or region variant can coexist, but cannot establish crop identity.
    # Require exact source blocks, crop hashes and no conflicting expected variant.
    diagnostics={}
    if review.get('pdf_sha256')==SOURCE_HASH and review.get('relationships_sha256')==sha(R):
        bank=blocks();diagrams={d['id']:d for d in load('diagram_inventory.json')}
        trusted=set(binding.get('matched_blocks',()))-set(binding.get('mismatched_blocks',()))
        for a,v in review['assets'].items():
            if a in good:continue
            d=diagrams.get(a,{});src=d.get('source',{});variants=src.get('runtime_variants',[])
            related={k:hits for k,hits in by_path.items() if re.search(r'/'+re.escape(a)+r'(?:_|\.)',k)}
            diag={'reason':'not_checked','runtime_asset_matched':a in bound,'related_manifest_paths':sorted(related)};diagnostics[a]=diag
            def reject(reason):diag['reason']=reason
            if a in conflicts:reject('conflicting_runtime_asset');continue
            if v['variants']:reject('reviewed_variant_not_verified');continue
            if not variants or any(x.get('included_in_reference_zip') is not False for x in variants):reject('not_reviewed_crop_only');continue
            if src.get('asset_id')!=a or src.get('pdf_pages')!=[v['page']] or src.get('source_sha256')!=v['source_sha256']:reject('source_identity_mismatch');continue
            ids={k for k,b in bank.items() if b.get('figure_ids')==[a] and b.get('pdf_pages')==[v['page']] and b.get('kind') in ('figure','figure_caption')}
            diag['block_ids']=sorted(ids);diag['untrusted_blocks']=sorted(ids-trusted)
            if len(ids)!=2 or {bank[k]['kind'] for k in ids}!={'figure','figure_caption'} or not ids<=trusted:reject('figure_caption_unbound');continue
            expected={x['path']:x['sha256'] for x in variants}
            if src.get('source_path'):expected[src['source_path']]=src['source_sha256']
            # Verify actual bytes of every same-figure entry; known region paths
            # must also match their independent source hashes. Unrecognized paths
            # are NOT evidence for this proof, even if their manifest hash is valid.
            invalid=[]
            for k,hits in related.items():
                if len(hits)!=1:invalid.append(k);continue
                rel,h=hits[0];f=(root/rel).resolve()
                if not f.is_relative_to(root) or not f.is_file() or sha(f)!=h or (k in expected and h!=expected[k]):invalid.append(k)
            if invalid:diag['invalid_paths']=invalid;reject('related_runtime_file_conflict');continue
            f=(P/v['crop']).resolve()
            if not f.is_relative_to(P) or not f.is_file() or sha(f)!=v['crop_sha256']:reject('crop_integrity_failure');continue
            crops[a]={'mode':'reviewed_pdf_crop_and_runtime_caption','block_ids':sorted(ids),'page':v['page'],'crop_sha256':v['crop_sha256'],'runtime_image_identity_claimed':False,'coexisting_manifest_paths':sorted(related)}
            diag['reason']='verified_pdf_crop'
    return dict(binding,matched_assets=frozenset(set(good)|set(crops)),source_crop_bindings=crops,visual_binding_diagnostics=diagnostics),good

class VisualPlanner:
    def __init__(self,binding):
        t=time.perf_counter();self.review=json.loads((P/'review.json').read_text());m=self.review
        if m['pdf_sha256']!=SOURCE_HASH or sha(R)!=m['relationships_sha256']:raise ValueError('visual source identity')
        for a,v in m['assets'].items():
            path=(P/v['crop']).resolve();b=v['bbox']
            if not path.is_relative_to(P) or sha(path)!=v['crop_sha256'] or len(b)!=4 or not (0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1):raise ValueError('visual crop '+a)
        rows={r['id']:r for r in json.loads(R.read_text())['records'] if r.get('asset_id')}
        if set(rows)!=set(m['review']):raise ValueError('review inventory')
        self.bound=frozenset(binding.get('matched_assets',()))-frozenset(binding.get('conflicting_assets',()))-frozenset(binding.get('mismatched_assets',()))
        self.rows={};self.props={};self.questions={};self.assets=m['assets'];self.ports=defaultdict(dict)
        for rid,r in rows.items():
            review=m['review'][rid];a=r['asset_id']
            if review['asset']!=a or r['scope']!=a or r['source']['pdf_pages']!=[self.assets[a]['page']] or r.get('contradiction') or r.get('automatic_answer_allowed') is not False:raise ValueError('record identity '+rid)
            if review['status']!='figure_reviewed':continue
            self.rows[rid]=r
            # Matching whole proposition, not a substring, nor fuzzy aliases.
            os=aliases(r['object']) if isinstance(r['object'],str) else (rendered_obj(r),)
            for s in aliases(r['subject']):
                for o in os:
                    k=(a,norm(proposition(r,s,o)))
                    if k in self.props and self.props[k]!=rid:raise ValueError('ambiguous proposition')
                    self.props[k]=rid
            question=stems(r)
            if question:
                k=(a,norm(question));assert k not in self.questions;self.questions[k]=rid
            if r['predicate']=='forwards_from_port_2':self.ports[(a,r['subject'])][r['object']]=rid
        self.info={'reviewed':len(self.rows),'quarantine':len(rows)-len(self.rows),'figures':len(self.assets),'bound_figures':len(self.bound&self.assets.keys()),'startup_ms':(time.perf_counter()-t)*1000,'new_model_parameters':0,'source_crop_bindings':binding.get('source_crop_bindings',{}),'visual_binding_diagnostics':binding.get('visual_binding_diagnostics',{})}
    def evidence(self,rid):
        r=self.rows[rid];v=self.assets[r['asset_id']]
        return {'record':rid,'asset':r['asset_id'],'page':v['page'],'bbox':v['bbox'],'crop_sha256':v['crop_sha256'],'region_granularity':v['region_granularity']}
    def claim(self,a,text):
        # Explicit parenthesized negation, complete expression; no general NOT parsing.
        n=norm(text);m=re.fullmatch(r'không đúng rằng \((.+)\)',n);neg=m is not None
        if neg:n=m[1]
        # Closed grammar of 2-4 scoped atoms. No precedence guessing or partial matches.
        for sep,is_and in (('; đồng thời ',True),('; hoặc ',False)):
            if sep in n:
                parts=n.split(sep)
                if not 2<=len(parts)<=4 or any('; ' in part for part in parts) or len(set(parts))!=len(parts):return State.UNKNOWN,[]
                checks=[self.claim(a,part) for part in parts]
                if any(st==State.UNKNOWN for st,_ in checks):return State.UNKNOWN,[]
                hit=all(st==State.PASS for st,_ in checks) if is_and else any(st==State.PASS for st,_ in checks)
                st=State.PASS if hit!=neg else State.FAIL
                return st,sorted(set(i for _,ids in checks for i in ids))
        rid=self.props.get((a,n))
        if rid is None:return State.UNKNOWN,[]
        return (State.FAIL if neg else State.PASS),[rid]
    def scalar(self,r,option):
        p=r['predicate'];v=r['object'];s=norm(option)
        if p=='layer':
            m=re.fullmatch(r'(?:lớp )?([1-7])',s);return None if not m else int(m[1])
        if p=='bit_length':
            m=re.fullmatch(r'(\d{1,3}) bit',s);return None if not m else int(m[1])
        if p in ('allowed_bit_lengths','bit_range'):
            sep=r'\s*(?:hoặc|/)\s*' if p=='allowed_bit_lengths' else r'\s*(?:–|-|đến|\.\.\.)\s*'
            m=re.fullmatch(r'(\d{1,3})'+sep+r'(\d{1,3}) bit',s)
            if not m:return None
            a,b=map(int,m.groups());return sorted([a,b]) if p=='allowed_bit_lengths' else [a,b] if a<=b else None
        if p=='polarity':return {'điện áp dương':'positive voltage','điện áp âm':'negative voltage','positive voltage':'positive voltage','negative voltage':'negative voltage'}.get(s)
        if p in ('layer_1','layer_2'):
            # Only mutually exclusive, known labels. Not arbitrary prose.
            return {'fdl':'FDL','mbp (iec 1158-2)':'MBP IEC 1158-2','mbp iec 1158-2':'MBP IEC 1158-2','fms':'FMS'}.get(s)
        return None
    def inspect(self,raw,budget_ms=80):
        t=time.perf_counter();out={'candidate':None,'reason':'unsupported','route':'DEV40_VISUAL_SHADOW','raw_sha256':raw_id(raw) if isinstance(raw,str) else None,'automatic_answer_allowed':False,'model_calls':0,'checks':{},'proof_ids':[],'asset':None}
        try:
            if type(raw) is not str or len(raw)>3000 or not 0<budget_ms<=200:return out
            item=split_sample(raw)
            if not item:return out
            (_,kind),stem,opts=item
            if not 2<=len(opts)<=4 or list(opts)!=list('ABCD'[:len(opts)]) or len(set(map(norm,opts.values())))!=len(opts):return out
            # Explicit figure number and full stem; no other image context.
            m=re.fullmatch(r'(?:Theo|Trong) Hình (\d{1,2})\.(\d{1,2}),\s*(.+)',stem.strip(),re.I|re.S)
            if not m:return out
            a=f'fig_{m[1]}_{m[2]}';out['asset']=a
            if a not in self.assets or a not in self.bound:out['reason']='asset_unbound';return out
            text=m[3];states={};ids={}
            if kind=='true_false':
                if {k:norm(v) for k,v in opts.items()}!={'A':'đúng','B':'sai'}:return out
                st,rs=self.claim(a,text)
                if st==State.UNKNOWN:return out
                states={'A':st,'B':State.FAIL if st==State.PASS else State.PASS};ids={k:rs for k in states}
            elif norm(text) in ('những nhận định nào đúng','nhận định nào đúng','những nhận định nào sai','nhận định nào sai'):
                for k,v in opts.items():
                    st,rs=self.claim(a,v)
                    if st==State.UNKNOWN:return out
                    if norm(text).endswith('sai'):st=State.FAIL if st==State.PASS else State.PASS
                    states[k]=st;ids[k]=rs
            elif (a,norm(text)) in self.questions:
                rid=self.questions[a,norm(text)];r=self.rows[rid];vals=[self.scalar(r,v) for v in opts.values()]
                if any(v is None for v in vals) or len(set(map(str,vals)))!=len(vals):return out
                for k,v in zip(opts,vals):states[k]=State.PASS if v==r['object'] else State.FAIL;ids[k]=[rid]
            elif a=='fig_4_11' and re.fullmatch(r'khung dữ liệu can (chuẩn|mở rộng) có (\d) byte dữ liệu, tổng số bit từ sof đến eof là bao nhiêu nếu bỏ qua bit nhồi và khoảng cách giữa khung',norm(text)):
                mm=re.fullmatch(r'khung dữ liệu can (chuẩn|mở rộng) có (\d) byte dữ liệu, tổng số bit từ sof đến eof là bao nhiêu nếu bỏ qua bit nhồi và khoảng cách giữa khung',norm(text));n=int(mm[2])
                if n>8:return out
                proof=[f'edge_diagram_{i:03d}' for i in range(71,80)]
                fixed=sum(self.rows[i]['object'] for i in proof[:7]);arb=self.rows[proof[7]]['object'][int(mm[1]=='mở rộng')];bits=fixed+arb+8*n
                vals=[]
                for opt in opts.values():
                    v=re.fullmatch(r'(\d{1,3}) bit',norm(opt))
                    if not v:return out
                    vals.append(int(v[1]))
                if len(set(vals))!=len(vals):return out
                for k,v in zip(opts,vals):states[k]=State.PASS if v==bits else State.FAIL;ids[k]=proof
                out['calculation']={'fixed_fields_bits':fixed,'arbitration_bits':arb,'data_bits':8*n,'total_bits':bits,'excluded':['bit stuffing','interframe space']}
            elif a=='fig_3_28' and norm(text) in ('hub chuyển từ cổng 2 đến những cổng nào','switch chuyển từ cổng 2 đến những cổng nào','hub chuyển từ cổng 2 đến cổng nào','switch chuyển từ cổng 2 đến cổng nào'):
                subject='Hub' if norm(text).startswith('hub') else 'Switch';ports=self.ports[a,subject];vals=[]
                for v in opts.values():
                    mm=re.fullmatch(r'(?:cổng )?([1-6])',norm(v))
                    if not mm:return out
                    vals.append(int(mm[1]))
                if len(set(vals))!=len(vals):return out
                # Explicitly drawn forwarding arrows form a closed set ONLY for this example.
                for k,v in zip(opts,vals):states[k]=State.PASS if v in ports else State.FAIL;ids[k]=list(ports.values())
            else:return out
            out['checks']={k:{'state':v.value,'evidence':[self.evidence(i) for i in ids[k]]} for k,v in states.items()};out['proof_ids']=sorted(set(i for rs in ids.values() for i in rs));v=canonical(verify_options(states,kind),kind,opts)
            if v is None:out['reason']='ambiguous_options';return out
            if (time.perf_counter()-t)*1000>=budget_ms:out['reason']='budget';return out
            out['candidate']=v;out['reason']=None;return out
        except (ValueError,TypeError,KeyError,AttributeError):return out
        finally:out['latency_ms']=(time.perf_counter()-t)*1000
