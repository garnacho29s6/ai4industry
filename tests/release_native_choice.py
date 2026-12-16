"""Pinned parser + validator gate, no weights required, no gold consulted."""
import itertools,json
from sample_parser import engine_probe,split_sample
from fullbook.compiler.choice_funnel import validate_candidate
from v215_overlay import install
install('v215_balanced')
rows=json.load(open('/qa/v226_dev2_text_cases.json'))+json.load(open('/qa/v226_dev214_cases.json'))
n=0
for row in rows:
 if row['kind']!='multi_answer':continue
 q,_=engine_probe(row['raw']);item=split_sample(row['raw']);keys=list(item[2]);assert q['options']==item[2]
 for count in range(2,len(keys)+1):
  for labels in itertools.combinations(keys,count):
   result=validate_candidate(''.join(labels),item,q)
   assert result is not None,(row['id'],labels,result)
   n+=1
 assert validate_candidate(keys[0],item,q) is None
 assert validate_candidate('Z'+keys[0],item,q) is None
print('CHOICE_NATIVE_VALIDATED_SUBSETS',n)
