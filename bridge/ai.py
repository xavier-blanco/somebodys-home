#!/usr/bin/env python3
"""The AIs the character can use: whichever already work on this computer, with the account they are signed in to. No keys.
   ai.py                  lists the ones it finds
   ai.py --test claude    asks it a test question"""
import asyncio,json,os,shutil,sys,tempfile,time,urllib.request
NAMES=dict(claude='Claude Code',codex='Codex (ChatGPT)',gemini='Gemini CLI',ollama='Ollama (local)',lmstudio='LM Studio (local)')
OLLAMA=os.environ.get('OLLAMA_URL','http://127.0.0.1:11434');LMSTUDIO=os.environ.get('LMSTUDIO_URL','http://127.0.0.1:1234')
TIMEOUT=60
HIDDEN=0x08000000 if os.name=='nt' else 0      # on Windows, no black window

def script(chat): return '\n'.join(f'{"PLAYER" if q=="user" else "YOU"}: {t}' for q,t in chat)+'\n\nNow write what YOU say. If it is a reply, use the language of the last PLAYER line that is not in brackets.'
def extract(t):
    "the JSON object found in the answer, even if it comes inside a code block"
    a,b=t.find('{'),t.rfind('}')
    if a<0 or b<a: raise RuntimeError('answer without JSON: '+t[:200])
    return json.loads(t[a:b+1])
def as_json(schema): return '\n\nDo not use tools. Reply ONLY with a JSON object, nothing else, that matches this schema:\n'+json.dumps(schema,ensure_ascii=False)
async def execute(command,stdin,d):
    exe=shutil.which(command[0])
    if not exe: raise RuntimeError(f'cannot find {command[0]}')
    p=await asyncio.create_subprocess_exec(exe,*command[1:],cwd=d,creationflags=HIDDEN,stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    try: o,e=await asyncio.wait_for(p.communicate(stdin.encode()),TIMEOUT)
    except asyncio.TimeoutError: p.kill();raise RuntimeError(f'{command[0]} is taking too long')
    if p.returncode: raise RuntimeError((e or o).decode(errors='replace')[-400:])
    return o.decode()
def request(url,data=None,timeout=TIMEOUT):
    r=urllib.request.Request(url,json.dumps(data).encode() if data else None,{'Content-Type':'application/json'})
    with urllib.request.urlopen(r,timeout=timeout) as f: return json.load(f)
def messages(system,chat): return [dict(role='system',content=system)]+[dict(role=q,content=t) for q,t in chat]

async def claude(system,chat,model,schema):
    with tempfile.TemporaryDirectory() as d:
        r=json.loads(await execute(['claude','-p','--safe-mode','--model',model or 'haiku','--tools','','--strict-mcp-config','--no-session-persistence',
            '--output-format','json','--json-schema',json.dumps(schema),'--system-prompt',system],script(chat),d))
    return r.get('structured_output') or extract(r['result'])
async def codex(system,chat,model,schema):
    with tempfile.TemporaryDirectory() as d:
        f,o=os.path.join(d,'schema.json'),os.path.join(d,'answer.txt')
        with open(f,'w') as g: json.dump(schema,g)
        await execute(['codex','exec','--skip-git-repo-check','--ephemeral','--sandbox','read-only','--output-schema',f,'-o',o,*(['-m',model] if model else []),'-'],
            system+as_json(schema)+'\n\n'+script(chat),d)
        with open(o,encoding='utf-8') as g: return extract(g.read())
async def gemini(system,chat,model,schema):
    with tempfile.TemporaryDirectory() as d:
        r=json.loads(await execute(['gemini','--skip-trust','--output-format','json',*(['-m',model] if model else []),'-p','Answer now, with the JSON only.'],system+as_json(schema)+'\n\n'+script(chat),d))
    return extract(r['response'])
async def ollama(system,chat,model,schema):
    m=model or models('ollama')[0]
    r=await asyncio.to_thread(request,OLLAMA+'/api/chat',dict(model=m,messages=messages(system+as_json(schema),chat),format=schema,stream=False))
    return extract(r['message']['content'])
async def lmstudio(system,chat,model,schema):
    m=model or models('lmstudio')[0]
    r=await asyncio.to_thread(request,LMSTUDIO+'/v1/chat/completions',dict(model=m,messages=messages(system+as_json(schema),chat),
        response_format=dict(type='json_schema',json_schema=dict(name='answer',strict=True,schema=schema))))
    return extract(r['choices'][0]['message']['content'])
AIS=dict(claude=claude,codex=codex,gemini=gemini,ollama=ollama,lmstudio=lmstudio)

def models(which):
    "chat models of a local AI; empty if it is not running"
    try:
        l=[m['name'] for m in request(OLLAMA+'/api/tags',timeout=2)['models']] if which=='ollama' else [m['id'] for m in request(LMSTUDIO+'/v1/models',timeout=2)['data']]
        return [m for m in l if 'embed' not in m.lower()]
    except Exception: return []
def detect(): return [k for k in('claude','codex','gemini') if shutil.which(k)]+[k for k in('ollama','lmstudio') if models(k)]
async def ask(which,system,chat,model,schema):
    "asks, and fills in whatever the AI forgot, so that a small model does not break anything"
    r=await AIS[which](system,chat,model,schema);p=schema['properties']
    if 'dialogue' in p:
        r['dialogue']=[dict(me=bool(x.get('me')),text=x['text'].strip()) for x in r.get('dialogue') or [] if isinstance(x,dict) and isinstance(x.get('text'),str) and x['text'].strip()]
        if not r['dialogue']: raise RuntimeError('empty answer')
    for k,v in p.items():
        if k=='dialogue': continue
        if k not in r or not isinstance(r[k],str) or ('enum' in v and r[k] not in v['enum']): r[k]={'action':'none','mood':'same'}.get(k,'')
    if 'dialogue' not in p and not any(r[k].strip() for k in('text','letter') if k in p): raise RuntimeError('empty answer')
    return r
def test(which,model=None):
    t=time.time();r=asyncio.run(ask(which,'You are a tiny person who lives inside a Commodore 64. Answer with one short sentence, in the language you are spoken to.',[['user','hello! are you there?']],model,
        {"type":"object","properties":{"text":{"type":"string"}},"required":["text"],"additionalProperties":False}))
    return r['text'],time.time()-t
if __name__=='__main__':
    if '--test' in sys.argv:
        c=sys.argv[sys.argv.index('--test')+1];t,s=test(c);print(f'{NAMES[c]}: "{t}" ({s:.1f} s)')
    else:
        for k in detect() or [None]: print(f'{k}: {NAMES[k]}' if k else 'No AI found.')
