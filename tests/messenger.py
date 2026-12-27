# another AI visits the house through bridge/mcp.py: messages, care, wrong key, and messages while the player is typing (simulated AI)
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import json,subprocess,tempfile,threading
from lcp import *
from play import free_port
T=tempfile.mkdtemp();P=free_port();os.environ['SAVE']=T
import mcp
br=subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain','echo','--port',str(P),'--save',T,'--news','none','--initiative','0'],stdout=open(T+'/log','w'),stderr=subprocess.STDOUT);time.sleep(.8)
def ask(n,**a): r=mcp.handle(dict(method='tools/call',params=dict(name=n,arguments=a)));return ('! ' if r['isError'] else '')+r['content'][0]['text']
def check(what,ok,detail=''): print('ok  ' if ok else 'FAIL',what,'' if ok else detail,flush=True);bad.append(what) if not ok else None
bad=[];check('game not connected yet','not running' in ask('house_status'))
v=VM(['-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],free_port());m=lambda a:v.mem(a,a)[0];lock=threading.Lock()
def bg(f):
    "asks while the emulator runs"
    r=[];t=threading.Thread(target=lambda:r.append(f()));t.start();acts=set();t0=time.time()
    while t.is_alive() and time.time()-t0<60: v.run(.05);acts.add(m(0x8f02))
    return (r or ['nothing came back'])[0]
def wait(f,s=20):
    t=time.time()
    while time.time()-t<s:
        if f(): return True
        v.run(.05)
    return False
def key(c): k=v.bp(0x4573);v.go(10);v.delbp(k);v.poke(0x30,[ord(c)]);v.run(.02)
try:
    v.undump(R+'build/home.vsf');v.resource('Acia1Enable',1);inject(v);v.poke(0x334,bytes(12));v.run(2)
    r=bg(lambda:ask('house_status'));check('status','"state"' in r and '"name"' in r,r)
    r=bg(lambda:ask('tell_character',message='play the piano',messenger='Claude'));check('message answered','"goes to"' in r or 'play piano' in r,r);check('and obeyed',wait(lambda:m(0x8f02) in(0x15,0x4f)),hex(m(0x8f02)))
    r=bg(lambda:ask('tell_character',message=''));check('empty message',r[0]=='!',r)
    v.poke(0x3551,[2]);bg(lambda:ask('look_after',what='water'));check('water arrives',wait(lambda:m(0x3551)>=5),m(0x3551))
    v.poke(0x3ef6,[1]);bg(lambda:ask('look_after',what='food'));check('food arrives',wait(lambda:m(0x3ef6)>=8,40),m(0x3ef6))
    check('unknown care',bg(lambda:ask('look_after',what='beer'))[0]=='!')
    for c in 'good mor': key(c)                       # the player is halfway through a phrase
    r=[];t=threading.Thread(target=lambda:r.append(ask('tell_character',message='light the fireplace')));t.start();v.run(1.5)
    for c in 'ning\r': key(c)
    ok=wait(lambda:not t.is_alive(),40);log=open(T+'/log').read();check('message while typing',ok and 'fireplace' in str(r),r);check("the player's phrase arrives whole",wait(lambda:'> good morning' in open(T+'/log').read()),log[-300:])
    f=T+'/door.json';d=json.load(open(f));check('only this user can read the key',os.name=='nt' or os.stat(f).st_mode&0o77==0)
    json.dump(dict(d,key='x'),open(f,'w'));check('wrong key refused',bg(lambda:ask('house_status'))[0]=='!');json.dump(d,open(f,'w'))
    check('conversation',wait(lambda:'good morning' in ask('recent_conversation')));check('diary with nothing yet','empty' in ask('read_diary'))
    check('no errors in the bridge','Traceback' not in open(T+'/log').read(),open(T+'/log').read()[-600:])
finally: v.kill();br.kill()
sys.exit(1 if bad else 0)
