"""Retrieval-only ablation; fixed authored gold sets, equal output budget."""
from intelligence import rank,expand
import time
CASES=[('production delivery',['delivery','acceptance','launch','payment','vendor','penalty']),('acceptance testing',['acceptance','payment','vendor']),('service activation',['launch','penalty']),('security certification',['work0','review0','pay0','charge0']),('data migration',['work1','review1','pay1','charge1']),('disaster recovery',['work2','review2','pay2','charge2']),('regional rollout',['work3','review3','pay3','charge3']),('hardware provisioning',['work4','review4','pay4','charge4']),('customer onboarding',['work5','review5','pay5','charge5'])]
def evaluate(g):
    ids={n.id for n in g.clauses()}; cases=[(q,set(gold)) for q,gold in CASES if set(gold)<=ids]; results=[]
    for method in ['keyword','vector','hybrid']:
        rows=[];start=time.perf_counter();label=''
        for q,gold in cases:
            seeds,label=rank(g,q,method,6 if method!='hybrid' else 2)
            found=set(list(expand(g,seeds,depth=3,limit=6)) if method=='hybrid' else seeds); tp=len(found&gold)
            rows.append({'query':q,'precision':tp/max(1,len(found)),'recall':tp/len(gold),'retrieved':sorted(found),'expected':sorted(gold)})
        results.append({'method':method,'backend':label,'precision':sum(r['precision'] for r in rows)/max(1,len(rows)),'recall':sum(r['recall'] for r in rows)/max(1,len(rows)),'elapsed_ms':round((time.perf_counter()-start)*1000,2),'cases':rows})
    return {'case_count':len(cases),'results':results,'scope':'Synthetic evidence retrieval ablation, six-result budget; hashed-token vectors, not semantic embeddings. No generated-answer or independent legal evaluation.'}
