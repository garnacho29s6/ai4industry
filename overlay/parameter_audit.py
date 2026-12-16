"""Count logical checkpoint tensor elements BEFORE NF4 packing, without loading weights.
Count all stored tensors (including buffers) conservatively; no weight-size/bit-width shortcut.
Only verified dense safetensors snapshots are supported. No OCR model included in this core.
"""
import argparse,json,math,struct,hashlib
from pathlib import Path
LIMIT=7_000_000_000

def header(path):
    with path.open('rb') as f:
        b=f.read(8)
        if len(b)!=8:raise ValueError(f'Truncated header: {path}')
        n=struct.unpack('<Q',b)[0]
        if not 2<=n<=100_000_000 or n>path.stat().st_size-8:raise ValueError(f'Invalid header: {path}')
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError('Duplicate header key')
                d[k]=v
            return d
        h=json.loads(f.read(n),object_pairs_hook=unique)
    h.pop('__metadata__',None);data_size=path.stat().st_size-8-n
    if not h:raise ValueError(f'Empty checkpoint {path}')
    sizes={'F64':8,'F32':4,'F16':2,'BF16':2,'I64':8,'I32':4,'I16':2,'I8':1,'U8':1,'BOOL':1,'U16':2,'U32':4,'U64':8}
    spans=[]
    for k,v in h.items():
        if v['dtype'] not in sizes or any(x<0 or type(x) is not int for x in v['shape']):raise ValueError('Unsupported tensor dtype/shape')
        a,b=v['data_offsets'];nbytes=math.prod(v['shape'])*sizes[v['dtype']]
        if not (0<=a<=b<=data_size and b-a==nbytes):raise ValueError('Invalid tensor offsets')
        spans.append((a,b))
    pos=0
    for a,b in sorted(spans):
        if a!=pos:raise ValueError('Overlapping or missing tensor data')
        pos=b
    if pos!=data_size:raise ValueError('Unaccounted tensor bytes')
    return h

def checkpoint(directory,adapter=False):
    directory=Path(directory);files=sorted(directory.glob('*.safetensors'))
    if not files:raise ValueError(f'No safetensors in {directory}')
    indexes=list(directory.glob('*.safetensors.index.json'))
    if len(indexes)>1:raise ValueError('Ambiguous checkpoint indexes')
    expected=json.loads(indexes[0].read_text())['weight_map'] if indexes else None
    if expected is not None and {p.name for p in files}!=set(expected.values()):raise ValueError('Missing/extra shard')
    if expected is None and len(files)!=1:raise ValueError('Multiple weights without index')
    config=json.loads((directory/('adapter_config.json' if adapter else 'config.json')).read_text())
    if config.get('quantization_config'):raise ValueError('Need original dense logical weights, not prequantized checkpoint')
    seen={};total=0;floats=0
    for file in files:
        for name,desc in header(file).items():
            if name in seen or (expected is not None and expected.get(name)!=file.name):raise ValueError('Duplicate/unindexed tensor')
            if any(s in name for s in ('quant_state','absmax','quant_map','qweight','qzeros')):raise ValueError('Packed weights unsupported')
            n=math.prod(desc['shape']);total+=n;floats+=n if desc['dtype'].startswith(('F','BF')) else 0;seen[name]=file.name
    if expected is not None and seen!=expected:raise ValueError('Index does not cover all tensors')
    return {'directory':directory.name,'tensor_count':len(seen),'stored_elements':total,'floating_elements':floats,'shards':[p.name for p in files]}

TII_SHA='4c7d103e4b50f15e485bbe450baacf47c698a965296a3d563cbd9c0d63054989'

def tii_budget(runtime):
    # The measured FTReady protocol records a separate learned intent classifier.
    # Locate its exact weight artifact using the immutable runtime release manifest.
    root=Path(runtime).resolve();manifest=json.loads((root/'release_manifest.json').read_text())
    candidates=[root/rel for rel,h in manifest.items() if h==TII_SHA]
    if not candidates:
        # Only small candidate files, never hash generator checkpoints a second time.
        candidates=[p for p in root.rglob('*') if p.is_file() and p.stat().st_size<=64*1024*1024
                    and 'tii' in str(p.relative_to(root)).lower() and hashlib.sha256(p.read_bytes()).hexdigest()==TII_SHA]
    if len(candidates)!=1:raise ValueError('TII weights not uniquely identified; cannot audit entire pipeline')
    p=candidates[0].resolve()
    if not p.is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest()!=TII_SHA:raise ValueError('TII hash mismatch')
    if p.suffix=='.gz':
        import gzip,io,tempfile
        cap=128*1024*1024
        with gzip.open(p,'rb') as f:raw=f.read(cap+1)
        if len(raw)>cap:raise ValueError('TII decompressed payload exceeds audit safety limit')
        try:obj=json.loads(raw)
        except (UnicodeDecodeError,json.JSONDecodeError):obj=None
        if isinstance(obj,(dict,list)):
            def numeric(x):
                if isinstance(x,(int,float,bool)):return 1
                if isinstance(x,list):return sum(map(numeric,x))
                if isinstance(x,dict):return sum(map(numeric,x.values()))
                return 0
            count=numeric(obj)
            if not count:raise ValueError('Empty numeric TII payload')
            bound=max(count,len(raw)*8);method='gzip JSON conservative file-bit reserve'
        elif raw.startswith(b'PK\x03\x04'):
            import numpy as np
            with np.load(io.BytesIO(raw),allow_pickle=False) as f:count=sum(f[k].size for k in f.files)
            bound=count;method='gzip NPZ elements'
        else:
            with tempfile.TemporaryDirectory() as d:
                temp=Path(d)/'tii.safetensors';temp.write_bytes(raw)
                count=sum(math.prod(v['shape']) for v in header(temp).values())
            bound=count;method='gzip safetensors elements'
    elif p.suffix=='.json':
        obj=json.loads(p.read_text())
        def numeric(x):
            if isinstance(x,(int,float,bool)):return 1
            if isinstance(x,list):return sum(map(numeric,x))
            if isinstance(x,dict):return sum(map(numeric,x.values()))
            return 0
        count=numeric(obj)
        # Conservative reserve for non-numeric metadata or serialized values.
        bound=max(count,p.stat().st_size*8)
        method='JSON numeric leaves plus conservative file-bit reserve (not exact learned parameter count)'
    elif p.suffix=='.npz':
        import numpy as np
        with np.load(p,allow_pickle=False) as f:count=sum(f[k].size for k in f.files)
        bound=count;method='sum of all NPZ array elements'
    elif p.suffix=='.safetensors':
        count=sum(math.prod(v['shape']) for v in header(p).values());bound=count;method='all safetensors elements'
    else:raise ValueError(f'Unrecognized TII weights format {p.suffix}; inspect manually')
    return {'path':str(p.relative_to(root)),'sha256':TII_SHA,'numeric_elements':int(count),'reserved_elements':int(bound),'method':method}

def audit(models,adapter,runtime=None):
    models=Path(models);adapter=Path(adapter)
    counts={'generator_including_vision':checkpoint(models/'generator'),'embedding':checkpoint(models/'encoder'),'lora':checkpoint(adapter,True)}
    budget=models/'budget_tokenizer'
    if not budget.is_dir():raise ValueError('Missing budget tokenizer snapshot')
    if any(p.is_file() and p.suffix in ('.safetensors','.bin','.pt','.pth','.onnx','.gguf') for p in budget.rglob('*')):
        raise ValueError('Unexpected neural weights in tokenizer-only directory')
    tii=tii_budget(runtime) if runtime is not None else None
    total=sum(x['stored_elements'] for x in counts.values())
    upper=total+(tii['reserved_elements'] if tii else 0)
    return {'components':counts,'total_stored_tensor_elements':total,'tii':tii,'budgeted_elements':upper,'limit':LIMIT,'remaining':LIMIT-upper,
            'checkpoint_budget_pass':tii is not None and 0<upper<=LIMIT,'ocr_included':False,
            'note':'Count all stored tensors including buffers; tied weights stored once. Assumes verified complete original dense checkpoints and no extra neural model. Not a count of packed NF4 storage. Final organizer interpretation and loaded-model verification remain required.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--models',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);a=p.parse_args()
    r=audit(a.models,a.adapter,a.runtime);a.out.write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)
    if not r['checkpoint_budget_pass']:raise SystemExit('7B checkpoint budget exceeded')
if __name__=='__main__':main()
