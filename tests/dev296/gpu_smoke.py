import json,sys,tempfile,math
from pathlib import Path
import numpy,torch,transformers,safetensors,pint,z3,networkx,pydantic,rapidfuzz,sentencepiece,tokenizers
from transformers import AutoTokenizer,AutoModel,AutoModelForSequenceClassification,BertConfig,XLMRobertaConfig,BertModel,XLMRobertaForSequenceClassification,PreTrainedTokenizerFast
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
from models import mean_pool
active=json.loads(Path(sys.argv[1]).read_text())
assert transformers.__version__=='4.57.6',transformers.__version__
assert str(torch.__version__)==active['torch']['version'] and torch.__file__==active['torch']['path']
assert numpy.__version__==active['numpy']['version'] and numpy.__file__==active['numpy']['path']
assert torch.cuda.is_available()
assert float(torch.from_numpy(numpy.array([1.,2.],dtype=numpy.float32)).to('cuda').sum().item())==3.0
print('IMPORTS',json.dumps({'numpy':numpy.__version__,'torch':str(torch.__version__),'transformers':transformers.__version__,'z3':z3.get_version_string(),'transformers_path':transformers.__file__}),flush=True)
for key in ('bge','e5'):
 with tempfile.TemporaryDirectory(prefix='tiny-encoder-') as tmp:
  common=dict(vocab_size=32,hidden_size=16,num_hidden_layers=1,num_attention_heads=2,intermediate_size=32,max_position_embeddings=64)
  if key=='bge':
   model=XLMRobertaForSequenceClassification(XLMRobertaConfig(**common,num_labels=1));cls=AutoModelForSequenceClassification;kw={}
  else:
   model=BertModel(BertConfig(**common),add_pooling_layer=False);cls=AutoModel;kw={'add_pooling_layer':False}
  model.save_pretrained(tmp,safe_serialization=True);del model
  tok=Tokenizer(WordLevel({'[PAD]':0,'[UNK]':1,'tốc':2,'độ':3,'truyền':4,'dữ':5,'liệu':6,'địa':7,'chỉ':8},unk_token='[UNK]'));tok.pre_tokenizer=Whitespace()
  PreTrainedTokenizerFast(tokenizer_object=tok,unk_token='[UNK]',pad_token='[PAD]').save_pretrained(tmp)
  t=AutoTokenizer.from_pretrained(tmp,local_files_only=True,trust_remote_code=False)
  m,info=cls.from_pretrained(tmp,local_files_only=True,trust_remote_code=False,use_safetensors=True,output_loading_info=True,**kw)
  assert not any(info.get(k) for k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs')),info
  m=m.eval().to(device='cuda',dtype=torch.float16)
  if key=='bge':inp=t(['tốc độ','tốc độ'],['truyền dữ liệu','địa chỉ'],padding=True,return_tensors='pt')
  else:inp=t(['tốc độ','truyền dữ liệu','địa chỉ'],padding=True,return_tensors='pt')
  if key=='bge':inp.pop('token_type_ids',None)
  inp={k:v.to('cuda') for k,v in inp.items()}
  with torch.inference_mode():
   if key=='bge':res=m(**inp).logits.float();assert tuple(res.shape)==(2,1)
   else:emb=mean_pool(m(**inp).last_hidden_state,inp['attention_mask']);res=emb[1:]@emb[0];assert tuple(res.shape)==(2,)
  assert torch.isfinite(res).all().item();torch.cuda.synchronize()
  print('TINY_GPU_SMOKE_PASS',key,flush=True)
  del m,inp,res
  torch.cuda.empty_cache()
