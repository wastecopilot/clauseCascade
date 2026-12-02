"""Local-first ClauseCascade. Native Relate is required unless --preview is explicit."""
import argparse, json, uuid, asyncio, os, time, logging
from pathlib import Path
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Annotated
from ai_provider import configured, config
from engine import Portfolio, RelateGraph, MemoryGraph, simulate
ROOT=Path(__file__).resolve().parent
class Scenario(BaseModel):
    source:str
    days:int=Field(ge=0,le=365)
class Compare(BaseModel):
    source:str
    days:list[Annotated[int, Field(ge=0,le=365)]]=Field(min_length=1,max_length=8)
class Search(BaseModel):
    query:str=Field(min_length=1,max_length=300)
class Turn(BaseModel):
    question:str=Field(max_length=300)
    answer:str=Field(max_length=8000)
class Investigation(Search):
    history:list[Turn]=Field(default_factory=list,max_length=3)
class Service:
    def __init__(self,preview=False,folder=None):
        self.preview=preview; self.graph=None; self.folder=Path(folder or ROOT/'workspace')/('preview' if preview else 'native'); self.folder.mkdir(parents=True,exist_ok=True)
        self.history=[]
    def start(self):
        manifest=self.folder/'current.json'
        if manifest.exists():
            m=json.loads(manifest.read_text(encoding='utf-8')); self.portfolio=Portfolio.model_validate(m['portfolio']); self.filename=m['file']
            self.graph=MemoryGraph(self.portfolio) if self.preview else RelateGraph(self.portfolio,self.folder/self.filename,existing=True)
        else: self.load(self.demo())
        h=self.folder/'history.json'
        if h.exists(): self.history=json.loads(h.read_text(encoding='utf-8'))
    def demo(self): return Portfolio.model_validate_json((ROOT/'data/demo.json').read_text(encoding='utf-8'))
    def write(self,path,obj):
        tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(path)
    def load(self,p):
        filename=f'{uuid.uuid4().hex}.rl'; new=MemoryGraph(p) if self.preview else RelateGraph(p,self.folder/filename)
        try: self.write(self.folder/'current.json',{'file':filename,'portfolio':p.model_dump(mode='json')})
        except Exception: new.close(); raise
        if self.graph: self.graph.close()
        self.graph=new; self.portfolio=p; self.filename=filename; self.history=[]; self.write(self.folder/'history.json',[])
        return self.snapshot()
    def snapshot(self):
        nodes=self.graph.clauses(); edges=[e.model_dump() for n in nodes for e in self.graph.neighbors(n.id)]
        from rules import unsupported_buffers
        return {'review_required':bool(unsupported_buffers(self.portfolio)), 'name':self.portfolio.name,'clauses':[n.model_dump(mode='json') for n in nodes],'edges':edges,'engine':self.graph.mode,'file':self.filename if not self.preview else None}
    def run(self,s,record=True):
        from rules import unsupported_buffers
        pending=bool(unsupported_buffers(self.portfolio))
        if pending and record: raise ValueError('This portfolio has unsupported legacy buffers. Export and review it before recording another simulation.')
        start=time.perf_counter(); r=simulate(self.graph,s.source,s.days); r['review_required']=pending; r['elapsed_ms']=round((time.perf_counter()-start)*1000,3)
        if record:
            self.history.insert(0,{'source':s.source,'days':s.days,'penalty':r['penalty_usd'],'affected':len(r['affected']),'time':time.strftime('%Y-%m-%d %H:%M:%S')}); self.history=self.history[:100]; self.write(self.folder/'history.json',self.history)
        return r
    def search(self,q):
        from intelligence import retrieve
        return retrieve(self.graph,q)
    def risks(self):
        p=self.snapshot(); incoming={n['id']:0 for n in p['clauses']}; outgoing=incoming.copy()
        for e in p['edges']: incoming[e['target']]+=1; outgoing[e['source']]+=1
        return [{'id':n['id'],'title':n['title'],'reference':n['reference'],'type':'Penalty exposure' if n['kind']=='penalty' else 'Dependency bottleneck','detail':f"${n['rate']}/day after {n['grace']} days; cap ${n['cap'] or 'none'}" if n['kind']=='penalty' else f"{outgoing[n['id']]} direct downstream dependencies",'severity':'High' if n['kind']=='penalty' else 'Review'} for n in p['clauses'] if n['kind']=='penalty' or outgoing[n['id']]>=2]
def create_app(preview=False,folder=None):
    worker=ThreadPoolExecutor(max_workers=1); service=Service(preview,folder)
    async def call(fn,*args):
        try: return await asyncio.get_running_loop().run_in_executor(worker,fn,*args)
        except ValueError as e: raise HTTPException(400,str(e)) from e
    @asynccontextmanager
    async def lifespan(app):
        try: await call(service.start); yield
        finally:
            if service.graph: await call(service.graph.close)
            worker.shutdown()
    app=FastAPI(title='ClauseCascade',version='5.0',lifespan=lifespan); app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        messages={'/api/search':'Enter a search query between 1 and 300 characters.', '/api/simulate':'Choose a milestone and enter a whole-number delay from 0 to 365 days.', '/api/compare':'Enter 1–8 valid delays between 0 and 365 days.', '/api/portfolio':'Check your portfolio format, provisions and dependencies before importing.'}
        return JSONResponse(status_code=422,content={'message':messages.get(request.url.path,'Please check your input and try again.')})
    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        logging.getLogger(__name__).error("Request failed",exc_info=exc)
        return JSONResponse(status_code=500,content={"message":"The operation could not be completed. Please try again."})
    @app.get('/')
    def index(): return FileResponse(ROOT/'static/index.html',media_type='text/html; charset=utf-8')
    @app.get('/api/portfolio')
    async def portfolio(): return await call(service.snapshot)
    @app.post('/api/portfolio')
    async def upload(p:Portfolio):
        from rules import unsupported_buffers
        if unsupported_buffers(p):
            raise HTTPException(400,'A nonzero buffer requires an explicit schedule-float allowance in both the source quotation and dependency explanation. Ordinary milestone offsets are not buffers. Review the dependency before importing.')
        return await call(service.load,p)
    @app.post('/api/reset')
    async def reset(): return await call(service.load,service.demo())
    @app.post('/api/simulate')
    async def run(s:Scenario): return await call(service.run,s)
    @app.post('/api/compare')
    async def compare(s:Compare): return [await call(service.run,Scenario(source=s.source,days=d),False) for d in s.days]
    @app.post('/api/search')
    async def search(s:Search):
        if not s.query.strip(): return JSONResponse(status_code=422,content={'message':'Enter a keyword or question to investigate your contracts.'})
        return await call(service.search,s.query.strip())
    @app.get('/api/risks')
    async def risks(): return await call(service.risks)
    @app.get('/api/history')
    async def history(): return await call(lambda:list(service.history))
    @app.get('/api/health')
    async def health(): return {'status':'ok','engine':(await call(service.snapshot))['engine']}
    @app.get('/api/graph-file')
    async def graphfile():
        # Never copy an open database file: use the portable validated JSON export instead.
        return await call(service.snapshot)
    @app.get('/api/capabilities')
    async def capabilities(): return {'ai':configured(), 'native':not preview, 'provider':config()[0], 'model':config()[2]}
    @app.post('/api/documents')
    async def documents(files:list[UploadFile]=File(...), consent:bool=Form(False)):
        from intelligence import extract_documents,draft
        if not consent: raise HTTPException(400,'Confirm permission to send document text to the configured AI provider.')
        if not 1<=len(files)<=10: raise HTTPException(400,'Upload 1–10 documents.')
        items=[]; total=0
        for f in files:
            name=Path(f.filename or '').name
            if not name.lower().endswith(('.pdf','.txt')): raise HTTPException(400,'Use PDF or TXT documents.')
            data=await f.read(10_000_001);total+=len(data)
            if total>10_000_000: raise HTTPException(400,'Total upload limit is 10 MB.')
            items.append((name,data))
        try:
            docs=await asyncio.to_thread(extract_documents,items)
            return await asyncio.to_thread(draft,docs)
        except ValueError as e: raise HTTPException(400,str(e))
    @app.post('/api/investigate')
    async def investigation(s:Investigation):
        from intelligence import investigate
        if not s.query.strip(): raise HTTPException(400,'Enter a question first.')
        def checked_investigation():
            from rules import unsupported_buffers
            if unsupported_buffers(service.portfolio): raise ValueError('Review unsupported legacy buffers before AI investigation.')
            return investigate(service.graph,s.query.strip(),[t.model_dump() for t in s.history])
        return await call(checked_investigation)
    @app.get('/api/retrieval-evaluation')
    async def evaluation():
        from evaluation import evaluate
        return await call(evaluate,service.graph)
    @app.get('/api/recorded-evaluation')
    async def recorded(): return json.loads((ROOT/'rag_results.json').read_text(encoding='utf-8'))
    @app.post('/api/ai-check')
    async def ai_check():
        from ai_provider import chat
        try:
            result=await asyncio.to_thread(chat,[{'role':'user','content':'Reply with OK.'}])
            if not result.get('content'): raise ValueError('AI returned no text.')
            return {'message':'AI generation connection verified.'}
        except ValueError as e: raise HTTPException(400,str(e))
    return app
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--preview',action='store_true'); parser.add_argument('--port',type=int,default=8000); args=parser.parse_args()
    if not args.preview:
        try: import relate
        except ImportError: parser.error('Install requirements.txt; preview is not a Relate demo.')
    import uvicorn
    try:
        uvicorn.run(create_app(args.preview),host='127.0.0.1',port=args.port)
    except KeyboardInterrupt:
        pass
