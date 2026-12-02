"""Read-only MCP stdio tools over the local ClauseCascade HTTP API. Start app first."""
import json,sys,urllib.request
from mcp.server.fastmcp import FastMCP
mcp=FastMCP('ClauseCascade')
def get(path,data=None):
    req=urllib.request.Request('http://127.0.0.1:8000'+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
@mcp.tool()
def portfolio()->dict:
    """Read current contractual graph and source evidence."""
    return get('/api/portfolio')
@mcp.tool()
def compare_delay(milestone_id:str,days:int)->dict:
    """Calculate one scenario without changing the active portfolio or history."""
    return get('/api/compare',{'source':milestone_id,'days':[days]})[0]
@mcp.tool()
def search_evidence(query:str)->dict:
    """Retrieve connected evidence for a question."""
    return get('/api/search',{'query':query})
if __name__=='__main__':mcp.run(transport='stdio')
