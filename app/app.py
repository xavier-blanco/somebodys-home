#!/usr/bin/env python3
"""The page used to set up and play. This program serves it and only this computer can see it (127.0.0.1).
   app.py             opens it in the browser (and starts it if it was not running)
   app.py --server    only serves it; it shuts itself down if nobody is looking and no game is running"""
import json,os,re,secrets,subprocess,sys,threading,time,urllib.request,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
HERE=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(HERE).replace(os.sep,'/')+'/'
sys.path[:0]=[R+'tools',R+'bridge']
SETTINGS=R+'settings.json';DISK=R+'original/LCP0.D64';C64DISK=R+'c64-disk/lcp-ai.d64';SAVE=os.path.abspath(os.environ.get('SAVE',R+'save'))+'/'
INFO=R+'build/page.json';HIDDEN=0x08000000 if os.name=='nt' else 0;CHILD=dict(creationflags=HIDDEN)

def add_paths():
    "a program opened from an icon does not see what the Terminal sees: add the places where the AIs usually are"
    c=os.path.expanduser('~');more=[c+'/.local/bin',c+'/.claude/local',c+'/.npm-global/bin','/opt/homebrew/bin','/usr/local/bin'] if os.name!='nt' else [os.environ.get('APPDATA','')+'\\npm',c+'\\.local\\bin']
    if os.name!='nt':
        try: more=subprocess.run([os.environ.get('SHELL','/bin/sh'),'-lic','printf "\\n@@%s\\n" "$PATH"'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=6,start_new_session=True).stdout.decode(errors='replace').split('@@')[-1].split('\n')[0].split(':')+more
        except Exception: pass
    p=os.environ.get('PATH','').split(os.pathsep);os.environ['PATH']=os.pathsep.join(dict.fromkeys(x for x in p+more if x))
def load(f,d):
    try:
        with open(f,encoding='utf-8') as g: return json.load(g)
    except (OSError,ValueError): return d
def configure(**k):
    a=load(SETTINGS,{});a.update(k);a={x:v for x,v in a.items() if v not in(None,'')}
    with open(SETTINGS+'.tmp','w',encoding='utf-8') as f: json.dump(a,f,ensure_ascii=False,indent=1)
    os.replace(SETTINGS+'.tmp',SETTINGS)
class Failure(Exception):
    def __init__(s,code,detail=''): s.code,s.detail=code,str(detail)

class Game:
    def __init__(s): s.p=None;s.state='stopped';s.lines=[];s.ai_error='';s.lock=threading.Lock()
    def alive(s): return s.p is not None and s.p.poll() is None
    def start(s,name):
        with s.lock:
            if s.alive(): return
            s.lines=[];s.ai_error='';s.state='preparing'
            s.p=subprocess.Popen([sys.executable.replace('pythonw','python'),'-u',R+'tools/play.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                env={**os.environ,'LCP_APP':'1','PYTHONUTF8':'1','NAME':name or 'FRIEND'},cwd=R,**CHILD)
            threading.Thread(target=s.listen,args=(s.p,),daemon=True).start()
    def listen(s,p):
        for l in p.stdout:
            l=l.decode('utf-8','replace').rstrip()
            if l.startswith('@'):
                k,_,d=l[1:].partition(' ')
                if k=='ai-error': s.ai_error=d[-300:]
                elif k=='ai-ok': s.ai_error=''
                else: s.state=k
            elif l: s.lines=(s.lines+[l])[-60:]
        bad=p.wait()!=0;s.state='busy' if s.state=='busy' else 'error' if bad else 'stopped'
    def stop(s):
        if s.alive():
            try: s.p.stdin.write(b'\n');s.p.stdin.flush()
            except OSError: pass
game=Game();building=threading.Lock()

def state(q):
    from vm import find_vice
    from icon import exists
    a=load(SETTINGS,{});m=load(SAVE+'memory.json',{})
    return dict(settings=a,offer_icon=not a.get('icon') and not exists(),disk=os.path.exists(DISK),vice=bool(find_vice()) if a.get('mode')!='c64' else None,system={'darwin':'mac','win32':'windows'}.get(sys.platform,'linux'),
        house=os.path.exists(SAVE+'house.d64'),name=m.get('name',''),game=dict(state=game.state,alive=game.alive(),ai_error=game.ai_error,detail='\n'.join(game.lines[-12:]) if game.state=='error' else ''),
        stamp=os.path.getmtime(SAVE+'memory.json') if m else 0)
def ais(q):
    import ai
    return [dict(id=k,name=ai.NAMES[k],models=ai.models(k) if k in('ollama','lmstudio') else []) for k in ai.detect()]
def set_ai(q):
    import ai
    c=q.get('ai')
    if c not in ai.AIS: raise Failure('ai')
    try: t,_=ai.test(c,q.get('model') or None)
    except Exception as e: raise Failure('ai',e or type(e).__name__)
    configure(ai=c,model=q.get('model'));return dict(says=t)
def set_disk(body):
    from build import build
    if len(body) not in(174848,175531): raise Failure('size')
    with building:
        os.makedirs(R+'original',exist_ok=True);os.makedirs(R+'build',exist_ok=True);f=R+'build/uploaded.d64'
        with open(f,'wb') as g: g.write(body)
        try: build(f,R+'build/lcp-ai.d64')
        except SystemExit: raise Failure('edition')
        except Exception as e: raise Failure('edition',e)
        else:
            if os.path.exists(DISK): os.chmod(DISK,0o644)
            os.replace(f,DISK)
        finally:
            if os.path.exists(f): os.remove(f)
    return {}
def set_mode(q):
    m=q.get('mode');ip=(q.get('c64') or '').strip()
    if m not in('emulator','c64') or ip and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*(:\d{1,5})?',ip): raise Failure('ip')
    configure(mode=m,**(dict(c64=ip) if ip else {}));return {}
def c64_disk():
    from build import build
    with building:
        os.makedirs(os.path.dirname(C64DISK),exist_ok=True)
        if not os.path.exists(C64DISK) or os.path.getmtime(C64DISK)<max(map(os.path.getmtime,(R+'compiled/ai.bin',R+'compiled/table.bin',R+'bridge/poker.py'))): build(DISK,C64DISK,load(SETTINGS,{}).get('language','en'))
        with open(C64DISK,'rb') as f: return f.read()
def set_settings(q):
    if q.get('language') in('es','en'): configure(language=q['language'])      # the C64 disk carries the poker buttons in the language it was made with; if that changes, the bridge corrects them
    if q.get('order') in('newest','oldest'): configure(order=q['order'])
    if q.get('icon')=='no': configure(icon='no')      # don't offer it again
    if q.get('care') in('classic','easy'): configure(care=q['care'])
    if 'news' in q:
        n=(q['news'] or '').strip()
        if n not in('','none') and not re.match(r'https?://',n): raise Failure('news')
        configure(news=n)
    return {}
def play(q):
    a=load(SETTINGS,{})
    if not a.get('ai') or not a.get('mode') or not os.path.exists(DISK): raise Failure('missing')
    game.start(''.join(c for c in str(q.get('name','')) if c.isalpha() or c==' ')[:20]);return {}
def stop(q): game.stop();return {}
def memories(q):
    m=load(SAVE+'memory.json',{})
    return dict(name=m.get('name',''),player=m.get('player',''),diary=[dict(day=d,**m['diary'][d]) for d in sorted(m.get('diary',{}),reverse=True)],chat=[x for x in m.get('chat',[]) if not(x[0]=='user' and x[1].startswith('('))])
def icon(q):
    import icon
    try: p=icon.create()
    except Exception as e: raise Failure('icon',e)
    configure(icon='made');return dict(path=p)
GET=dict(state=state,ais=ais,memories=memories);POST=dict(ai=set_ai,mode=set_mode,settings=set_settings,play=play,stop=stop,icon=icon)

class Page(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def reply(s,body,kind='application/json; charset=utf-8',code=200,**extra):
        if not isinstance(body,bytes): body=json.dumps(body,ensure_ascii=False).encode()
        s.send_response(code)
        for k,v in {'Content-Type':kind,'Content-Length':len(body),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer',**{k.replace('_','-'):v for k,v in extra.items()}}.items(): s.send_header(k,str(v))
        s.end_headers();s.wfile.write(body)
    def handle_request(s,method):
        path,_,q=s.path.partition('?');port=s.server.server_port;key=s.server.key
        n=int(s.headers.get('Content-Length') or 0);body=s.rfile.read(min(n,400000))
        # only from this computer and with the key: another website open in the browser cannot touch anything
        if s.headers.get('Host') not in(f'127.0.0.1:{port}',f'localhost:{port}'): return s.reply({},code=403)
        s.server.last=time.monotonic()
        if method=='GET' and path in('/','/icon.png'):
            with open(HERE+('/index.html' if path=='/' else path),'rb') as f: return s.reply(f.read(),'text/html; charset=utf-8' if path=='/' else 'image/png')
        given=s.headers.get('X-Key') or (q[2:] if q.startswith('k=') else '')
        if not secrets.compare_digest(given.encode(),key.encode()): return s.reply({'error':'key'},code=403)
        try:
            k=path[5:] if path.startswith('/api/') else ''
            if method=='GET' and k=='c64-disk': return s.reply(c64_disk(),'application/octet-stream',Content_Disposition='attachment; filename="somebodys-home.d64"')
            if method=='POST' and k=='disk': return s.reply(set_disk(body))
            f=(GET if method=='GET' else POST).get(k)
            if not f: return s.reply({'error':'route'},code=404)
            s.reply(f(json.loads(body or b'{}') if method=='POST' else {}))
        except Failure as e: s.reply({'error':e.code,'detail':e.detail[-600:]},code=400)
        except (Exception,SystemExit) as e: s.reply({'error':'other','detail':f'{type(e).__name__}: {e}'[-600:]},code=500)
    def do_GET(s): s.handle_request('GET')
    def do_POST(s): s.handle_request('POST')

def serve():
    os.makedirs(R+'build',exist_ok=True);add_paths();sys.path.insert(0,HERE)
    s=ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('LCP_PAGE_PORT',0))),Page);s.daemon_threads=True;s.key=secrets.token_urlsafe(18);s.last=time.monotonic()
    with open(os.open(INFO,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),'w') as f: json.dump(dict(url=f'http://127.0.0.1:{s.server_port}',key=s.key),f)
    def watch():
        while 1:
            time.sleep(20)
            if not game.alive() and time.monotonic()-s.last>900: os.remove(INFO);os._exit(0)
    threading.Thread(target=watch,daemon=True).start();s.serve_forever()
def running():
    i=load(INFO,None)
    if not i: return
    try:
        with urllib.request.urlopen(urllib.request.Request(i['url']+'/api/state',headers={'X-Key':i['key']}),timeout=5) as r: r.read()
        return i['url']+'/#'+i['key']
    except Exception: return
def main():
    if '--server' in sys.argv: return serve()
    u=running()
    if not u:
        os.makedirs(R+'build',exist_ok=True)
        with open(R+'build/page.log','wb') as f: subprocess.Popen([sys.executable,os.path.abspath(__file__),'--server'],stdin=subprocess.DEVNULL,stdout=f,stderr=f,cwd=R,**(dict(creationflags=HIDDEN) if os.name=='nt' else dict(start_new_session=True)))
        t=time.time()
        while not u and time.time()-t<20: time.sleep(.3);u=running()
    if not u: raise SystemExit('It does not start / No arranca: '+R+'build/page.log')
    if '--url' in sys.argv: print(u);return
    if sys.platform=='darwin': subprocess.run(['open',u])
    else: webbrowser.open(u)
if __name__=='__main__': main()
