"""Provider routing; Gemini uses native generateContent to retain thought signatures."""
import os, json, logging, urllib.request, urllib.error, urllib.parse, uuid
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
log=logging.getLogger(__name__)
def config():
    p=os.getenv('AI_PROVIDER','gemini' if os.getenv('GEMINI_API_KEY') else 'openai').strip().lower()
    if p=='gemini':return p,os.getenv('GEMINI_API_KEY','').strip(),os.getenv('GEMINI_MODEL','gemini-3.5-flash-lite'),'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions'
    if p=='openai':return p,os.getenv('OPENAI_API_KEY','').strip(),os.getenv('OPENAI_MODEL','gpt-4.1-mini'),'https://api.openai.com/v1/chat/completions'
    raise ValueError('Select gemini or openai as AI_PROVIDER.')
def configured():return bool(config()[1])
def gemini_body(messages,tools):
    contents=[]; systems=[]; names={}
    def add(role,parts):
        if contents and contents[-1]['role']==role:contents[-1]['parts'].extend(parts)
        else:contents.append({'role':role,'parts':parts})
    for m in messages:
        role=m['role']
        if role=='system':systems.append({'text':m['content']});continue
        if role=='tool':
            try:result=json.loads(m['content'])
            except ValueError:result=m['content']
            name,native_id=names[m['tool_call_id']]; response={'name':name,'response':{'result':result}}
            if native_id:response['id']=native_id
            add('user',[{'functionResponse':response}]);continue
        if role=='assistant' and '_gemini_parts' in m:
            for c,part in zip(m.get('tool_calls',[]),[p for p in m['_gemini_parts'] if 'functionCall' in p]):names[c['id']]=(c['function']['name'],part['functionCall'].get('id'))
            add('model',m['_gemini_parts']);continue
        add('model' if role=='assistant' else 'user',[{'text':m.get('content') or ''}])
    body={'contents':contents}
    if systems:body['systemInstruction']={'parts':systems}
    if tools:
        decl=[]
        for t in tools:
            f=t['function']; schema=dict(f['parameters']);schema.pop('additionalProperties',None)
            decl.append({'name':f['name'],'description':f['description'],'parameters':schema})
        body['tools']=[{'functionDeclarations':decl}]
    return body

def gemini_message(data):
    parts=data['candidates'][0]['content']['parts']; calls=[]; texts=[]
    for p in parts:
        if 'functionCall' in p:
            f=p['functionCall'];calls.append({'id':f.get('id') or uuid.uuid4().hex,'type':'function','function':{'name':f['name'],'arguments':json.dumps(f.get('args',{}))}})
        elif 'text' in p and not p.get('thought'):texts.append(p['text'])
    return {'role':'assistant','content':'\n'.join(texts),'tool_calls':calls,'_gemini_parts':parts}

def chat(messages,tools=None):
    provider,key,model,url=config()
    if not key:raise ValueError(f'Configure {provider.upper()}_API_KEY locally to enable AI features.')
    if provider=='gemini':
        url='https://generativelanguage.googleapis.com/v1beta/models/'+urllib.parse.quote(model.removeprefix('models/'),safe='')+':generateContent'
        body=gemini_body(messages,tools);headers={'x-goog-api-key':key,'Content-Type':'application/json'}
    else:
        body={'model':model,'messages':messages};headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}
        if tools:body['tools']=tools
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=120) as r:
            data=json.load(r);return gemini_message(data) if provider=='gemini' else data['choices'][0]['message']
    except urllib.error.HTTPError as e:
        try:
            raw=json.loads(e.read()).get('error',{});code=raw.get('status') or raw.get('code') or 'unknown'; detail=str(raw.get('message','')).lower()
        except Exception:code='unknown';detail=''
        category=next((x for x in ('thought_signature','thoughtsignature','function','schema','quota','api key','model','role') if x in detail),'unspecified')
        log.warning('AI provider=%s HTTP=%s category=%s tools=%s turns=%s',provider,e.code,category,bool(tools),len(messages))
        if e.code==429:msg='AI quota or rate limit reached. Check your provider usage limits and try again.'
        elif e.code in (401,403) or 'api key' in detail:msg='AI authentication or access failed. Check your API key and project permissions.'
        elif e.code==404:msg='AI model unavailable. Check the configured model name and access.'
        elif e.code==400:msg='AI provider rejected the request. Check the selected model and developer logs.'
        else:msg='AI provider unavailable. Try again later.'
        raise ValueError(msg) from None
    except Exception as e:
        log.warning('AI provider=%s failure=%s',provider,type(e).__name__)
        raise ValueError('AI connection failed or returned an unexpected response. Try again.') from None
