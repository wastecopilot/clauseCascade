"""Deterministic ground truth for the fictional portfolio, not an LLM comparison."""
import argparse,json,time,tempfile
from pathlib import Path
from engine import Portfolio, MemoryGraph, RelateGraph, simulate
p=Portfolio.model_validate_json((Path(__file__).parent/'data/demo.json').read_text())
a=argparse.ArgumentParser(); a.add_argument('--preview',action='store_true'); args=a.parse_args()
with tempfile.TemporaryDirectory() as d:
 g=MemoryGraph(p) if args.preview else RelateGraph(p,Path(d)/'bench.rl')
 try:
  start=time.perf_counter(); correct=0; n=0
  for source in ['delivery','training']:
   for days in range(51):
    r=simulate(g,source,days)
    expected=set() if days==0 else ({'training'} if source=='training' else {'delivery','acceptance','payment','launch','vendor'}|({'penalty'} if days>5 else set()))
    penalty=min(max(days-5,0)*500,10000) if source=='delivery' else 0
    correct+=({c['id'] for c in r['affected']}==expected and int(r['penalty_usd'])==penalty and int(r['payment_at_risk_usd'])==(80000 if source=='delivery' and days>0 else 0)); n+=1
  print(json.dumps({'engine':g.mode,'cases':n,'passed':correct,'elapsed_ms':round((time.perf_counter()-start)*1000,2),'scope':'Synthetic fixture oracle; not independent legal validation or GraphRAG comparison.'},indent=2))
  if correct!=n: raise SystemExit(1)
 finally:g.close()
