"""Graph-backed, deterministic simulation. All money is calculated with Decimal."""
import json, os, re, threading
from pathlib import Path
from decimal import Decimal
from datetime import date, timedelta
from collections import deque
from pydantic import BaseModel, Field, model_validator, ConfigDict

class Clause(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id: str = Field(pattern=r'^[A-Za-z0-9_-]{1,60}$')
    contract: str = Field(min_length=1,max_length=200)
    title: str = Field(min_length=1,max_length=200)
    evidence: str = Field(min_length=1,max_length=8000)
    reference: str = Field(min_length=1,max_length=100)
    kind: str = Field(pattern='^(milestone|obligation|payment|penalty)$')
    baseline: date
    amount: int = Field(default=0,ge=0,le=100000000)
    grace: int = Field(default=0,ge=0,le=365)
    rate: int = Field(default=0,ge=0,le=1000000)
    cap: int = Field(default=0,ge=0,le=100000000)

class Edge(BaseModel):
    model_config=ConfigDict(extra='forbid')
    source: str
    target: str
    reason: str = Field(min_length=1,max_length=500)
    buffer: int = Field(default=0,ge=0,le=365)

class DraftPortfolio(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str = Field(min_length=1,max_length=200)
    clauses: list[Clause] = Field(min_length=1,max_length=200)
    edges: list[Edge] = Field(max_length=1000)
    @model_validator(mode='after')
    def validate_graph(self):
        ids={c.id for c in self.clauses}
        if len(ids)!=len(self.clauses): raise ValueError('Duplicate clause IDs')
        pairs=set(); adj={i:[] for i in ids}; degree=dict.fromkeys(ids,0)
        for e in self.edges:
            if e.source not in ids or e.target not in ids: raise ValueError('Unknown edge endpoint')
            if (e.source,e.target) in pairs: raise ValueError('Duplicate edge')
            pairs.add((e.source,e.target)); adj[e.source].append(e.target); degree[e.target]+=1
        queue=deque(i for i in ids if degree[i]==0); seen=0
        while queue:
            u=queue.popleft(); seen+=1
            for v in adj[u]:
                degree[v]-=1
                if degree[v]==0: queue.append(v)
        if seen!=len(ids): raise ValueError('Dependency graph must be acyclic')
        return self

class Portfolio(DraftPortfolio):
    @model_validator(mode='after')
    def require_milestone(self):
        if not any(c.kind=='milestone' for c in self.clauses): raise ValueError('Portfolio requires a milestone')
        return self

class MemoryGraph:
    mode='preview-memory (NOT Relate)'
    def __init__(self,p): self.p=p
    def neighbors(self,source): return [e for e in self.p.edges if e.source==source]
    def clauses(self): return self.p.clauses
    def close(self): pass

class RelateGraph:
    mode='RelateDB / embedded Cypher'
    def __init__(self,p,path,existing=False):
        import relate
        self.db=relate.connect(str(path))
        if existing: return
        try:
            self.db.execute('MATCH (n) DETACH DELETE n')
            for c in p.clauses:
                self.db.execute('CREATE (:Clause {id:$id, payload:$payload, title:$title, contract:$contract})', {'id':c.id,'payload':c.model_dump_json(),'title':c.title,'contract':c.contract})
            for e in p.edges:
                self.db.execute('MATCH (a:Clause {id:$source}), (b:Clause {id:$target}) CREATE (a)-[:TRIGGERS {reason:$reason, buffer:$buffer}]->(b)',e.model_dump())
            self.db.commit()
        except Exception:
            self.db.close(); raise
    def neighbors(self,source):
        return [Edge(source=source,target=r['target'],reason=r['reason'],buffer=r['buffer'] or 0) for r in self.db.execute('MATCH (a:Clause {id:$id})-[r:TRIGGERS]->(b:Clause) RETURN b.id AS target, r.reason AS reason, r.buffer AS buffer',{'id':source})]
    def clauses(self):
        return [Clause.model_validate_json(r['payload']) for r in self.db.execute('MATCH (n:Clause) RETURN n.payload AS payload')]
    def close(self): self.db.close()

def simulate(graph,source,days):
    if not 0<=days<=365: raise ValueError('Delay must be 0–365 days')
    nodes={c.id:c for c in graph.clauses()}
    if source not in nodes: raise ValueError('Unknown source clause')
    if nodes[source].kind!='milestone': raise ValueError('Select a milestone')
    paths={source:[source]}; reasons={source:[]}; delays={source:days}; queue=deque([source]); visited=set()
    while queue:
        u=queue.popleft(); visited.add(u)
        for e in sorted(graph.neighbors(u),key=lambda e:e.target):
            value=max(0,delays[u]-e.buffer)
            if e.target not in delays or value>delays[e.target]:
                delays[e.target]=value; paths[e.target]=paths[u]+[e.target]; reasons[e.target]=reasons[u]+[e.reason]; queue.append(e.target)
    traversals=len(visited)
    impacted=[]; penalty=Decimal(0); payment=Decimal(0)
    for cid,path in paths.items():
        c=nodes[cid]; effective=max(0,delays[cid]-c.grace) if c.kind=='penalty' else delays[cid]
        if effective==0: continue
        charge=Decimal(effective)*c.rate if c.kind=='penalty' else Decimal(0)
        if c.cap: charge=min(charge,Decimal(c.cap))
        penalty+=charge
        if c.kind=='payment': payment+=c.amount
        impacted.append(dict(**c.model_dump(mode='json'),path=path,reasons=reasons[cid],delay_days=effective,new_date=(c.baseline+timedelta(days=delays[cid])).isoformat() if c.kind!='penalty' else None,penalty_usd=str(charge)))
    return {'source':source,'days':days,'affected':impacted,'penalty_usd':str(penalty),'payment_at_risk_usd':str(payment),'visited_nodes':traversals,'engine':graph.mode,'assumptions':'Edges absorb their configured buffer; converging paths use the largest delay. Penalties apply grace and cap. USD only; no legal interpretation.'}
