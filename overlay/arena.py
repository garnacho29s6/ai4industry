"""Offline replay of measured per-request results. NOT a new live benchmark."""
import argparse,json,random,statistics,zipfile,math
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from ai4industry.scoring import parse,is_correct

def percentile(x,p):
 x=sorted(x);i=(len(x)-1)*p;lo=math.floor(i);hi=math.ceil(i);return x[lo]+(x[hi]-x[lo])*(i-lo)
def main():
 p=argparse.ArgumentParser();p.add_argument('predictions',type=Path);p.add_argument('bench',type=Path);p.add_argument('out',type=Path);p.add_argument('--seed',type=int,default=20261211);p.add_argument('--trials',type=int,default=2000);a=p.parse_args()
 with zipfile.ZipFile(a.bench) as z:gold={q['id']:q for q in json.loads(z.read('questions.json'))}
 rows=list(map(json.loads,a.predictions.read_text().splitlines()));assert len(rows)==len(gold) and {r['id'] for r in rows}==set(gold)
 assert len({r['protocol_hash'] for r in rows})==1
 obs=[]
 for r in rows:
  g=gold[r['id']];ans=parse(r['answer'],g);t=r.get('raw_input_seconds',r['seconds']);assert math.isfinite(t) and t>=0
  obs.append((is_correct(ans,g),t))
 rng=random.Random(a.seed);games=[]
 for _ in range(a.trials):
  draw=rng.sample(obs,5);games.append((sum(x[0] for x in draw),sum(x[1] for x in draw),draw[0][1],max(x[1] for x in draw)))
 t=[r[1] for r in games];n=len(games)
 out={'method':'replay of measured warm sequential requests; no networking or match overhead; sampled without replacement within match, repeated across trials','seed':a.seed,'trials':n,'questions':len(obs),'question_accuracy':sum(x[0] for x in obs)/len(obs),'question_mean':statistics.mean(x[1] for x in obs),'question_p50':percentile([x[1] for x in obs],.5),'question_p95':percentile([x[1] for x in obs],.95),'question_over_7':sum(x[1]>7 for x in obs)/len(obs),'five_correct_rate':sum(x[0]==5 for x in games)/n,'match_mean':statistics.mean(t),'match_p50':percentile(t,.5),'match_p95':percentile(t,.95),'first_question_p50':percentile([x[2] for x in games],.5),'match_any_over_7':sum(x[3]>7 for x in games)/n,'match_under_seconds':{str(k):sum(x<=k for x in t)/n for k in [10,15,20]},'scoring_note':'No win-rate prediction without official match scoring.'}
 ordered=[obs[i:i+5] for i in range(0,len(obs)-4,5)]; totals=[sum(x[1] for x in g) for g in ordered]
 out['ordered_5_request_groups']={'groups':len(ordered),'all_correct_rate':sum(all(x[0] for x in g) for g in ordered)/len(ordered),'mean_seconds':statistics.mean(totals),'p95_seconds':percentile(totals,.95),'note':'Consecutive measured requests grouped after inference; no match resets or network overhead.'}
 a.out.write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
