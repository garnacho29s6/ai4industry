"""Host-only evaluation: never pass gold or labels to a model worker."""
import statistics

def summarize(cases,rows,key):
 if len(rows)!=len(cases) or {x['id'] for x in rows}!={c['id'] for c in cases}:raise ValueError('incomplete worker rows')
 by={x['id']:x['report'] for x in rows};groups={}
 errors=[];wrong=[];wrong_links=[];negative_accepts=[];cpu_changed=[];pair_diagnostics=[]
 for c in cases:
  r=by[c['id']];group=c['expected_selection'];group='old_neural' if group=='neural' else group
  g=groups.setdefault(group,{'count':0,'correct':0,'candidates':0,'correct_candidates':0,'top_attribute_correct':0,'top_attribute_evaluated':0,'model_calls':0,'latency':[],'wrong_ids':[]})
  g['count']+=1;pred=r.get('candidate');ok=pred==c['answer'];g['correct']+=ok;g['candidates']+=pred is not None;g['correct_candidates']+=ok and pred is not None;g['model_calls']+=r.get('model_calls',0);g['latency'].append(r['latency_ms'])
  if not ok:g['wrong_ids'].append(c['id'])
  if r.get('error'):errors.append({'id':c['id'],'error':r['error']})
  if r.get('automatic_answer_allowed') is not False:errors.append({'id':c['id'],'error':'advisory invariant'})
  if group=='cpu' and (not ok or r.get('selection')!='unique_cpu' or r.get('model_calls')):cpu_changed.append(c['id'])
  if pred is not None and not ok:wrong.append(c['id'])
  ranks=list(r.get('rankings',{}).values());sel=list(r.get('selected_interpretation',{}).values());attr=c.get('expected_attribute')
  if attr and ranks:
   g['top_attribute_evaluated']+=1;g['top_attribute_correct']+=all(x['top']==attr for x in ranks)
  if attr and sel and not all(x['attribute']==attr for x in sel):wrong_links.append(c['id'])
  if group=='abstain' and (pred is not None or r.get('selection') in ('encoder','lexical') or any(x['accepted'] is not None for x in ranks)):negative_accepts.append(c['id'])
  if ranks:pair_diagnostics.append({'id':c['id'],'group':group,'top':[x['top'] for x in ranks],'accepted':[x['accepted'] for x in ranks],'expected_attribute':attr,'answer_correct':ok,'scores':[x['score'] for x in ranks],'margins':[x['margin'] for x in ranks]})
 for g in groups.values():
  g['p50_ms']=statistics.median(g.pop('latency'));g['coverage']=g['candidates']/g['count']
 old=groups['old_neural'];new=groups['encoder'];ab=groups['abstain'];cpu=groups['cpu']
 gate=(not errors and not wrong and not wrong_links and not negative_accepts and not cpu_changed and old['correct_candidates']>=2 and new['correct_candidates']>=8 and new['top_attribute_evaluated']==new['count'] and cpu['correct']==cpu['count'] and ab['correct']==ab['count'])
 return {'key':key,'groups':groups,'wrong_candidates':wrong,'wrong_links':wrong_links,'negative_link_accepts':negative_accepts,'cpu_changed':cpu_changed,'errors':errors,'rank_diagnostics':pair_diagnostics,'quality_gate':gate,'release_promotion':False,'scope':'source-led known probes, fixed heuristic thresholds, no independent calibration or holdout'}
