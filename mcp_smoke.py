"""Read-only actual stdio handshake; run with app on localhost:8000 and MCP SDK installed."""
import asyncio, sys, json, urllib.request
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=Path(__file__).resolve().parent

def local(path):
    with urllib.request.urlopen('http://127.0.0.1:8000'+path,timeout=10) as r:
        return json.load(r)

def unpack(r):
    if r.isError: raise RuntimeError('MCP tool returned an error')
    data=getattr(r,'structuredContent',None)
    if data is None:
        data=json.loads(next(c.text for c in r.content if getattr(c,'type',None)=='text'))
    if isinstance(data,dict) and set(data)=={'result'}: return data['result']
    return data

async def main():
    active=local('/api/portfolio')
    if active.get('review_required'): raise RuntimeError('Correct legacy buffers before testing.')
    before=local('/api/history')
    params=StdioServerParameters(command=sys.executable,args=[str(ROOT/'mcp_server.py')])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            names={t.name for t in (await session.list_tools()).tools}
            assert {'portfolio','compare_delay','search_evidence'}<=names,names
            portfolio=unpack(await session.call_tool('portfolio',arguments={}))
            assert portfolio['name']==active['name']
            n=next(c for c in portfolio['clauses'] if c['kind']=='milestone')
            r=unpack(await session.call_tool('compare_delay',arguments={'milestone_id':n['id'],'days':20}))
            assert r['source']==n['id'] and r['days']==20
            ev=unpack(await session.call_tool('search_evidence',arguments={'query':n['title']}))
            assert isinstance(ev['results'],list) and ev['results']
            assert local('/api/history')==before
            print('PASS: MCP handshake, tool listing, portfolio, delay simulation, evidence retrieval and unchanged history. Engine:',r['engine'])
if __name__=='__main__':
    asyncio.run(main())
