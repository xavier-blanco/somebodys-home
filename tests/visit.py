# the player enters the house. visit.py normal|cut|ask|invite|phone   (simulated AI; table, dog and character, as they were)
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import subprocess,tempfile,json
from lcp import *
from play import free_port
q=sys.argv[1];P=free_port();T=tempfile.mkdtemp();D=R+f'build/visit_{q}'
sy={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/visit.sym') if '= $' in l}
json.dump(dict(memories=['a','b','c'],days=['2026-01-01','2026-01-02','2026-01-03'],chat=[],diary={}),open(T+'/memory.json','w'))
def bridge(): return subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain','echo','--port',str(P),'--save',T,'--news','none','--initiative','0.05' if q=='invite' else '99'],stdout=open(D+'.txt','a'),stderr=subprocess.STDOUT,env={**os.environ,'VISIT_SECONDS':'12' if q=='normal' else '99'})
open(D+'.txt','w').close();br=bridge();time.sleep(.5)
v=VM(['+warp','-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],free_port())
def say(t):
    for c in t+'\r':
        k=v.bp(0x4573);v.go(10);v.delbp(k);v.poke(0x30,[ord(c)]);v.run(.09)
m=lambda a:v.mem(a,a)[0];inside=lambda:m(0x18f5)==0x4c and m(sy['mode'])==1;t0=time.time()
def wait(f,s):
    t=time.time()
    while time.time()-t<s:
        if f(): return True
        v.run(.3)
    return False
def d(*a): print(f'{q} {time.time()-t0:5.1f}',*a,flush=True)
clean=lambda:v.mem(0xc998,0xcbd8)==table and v.mem(0xc04f,0xc052)==b'\xec\x0c\xc0\xf0' and v.mem(0x18f5,0x18f7)==b'\xa9\xfa\xcd' and v.mem(0x1697,0x1698)==b'\xbf\x14' and m(0xaa3)==0x20
try:
    v.undump(R+'build/home.vsf');v.resource('Acia1Enable',1);inject(v);v.poke(0x334,bytes(12));table=v.mem(0xc998,0xcbd8);v.run(2)
    if q=='invite':
        ok=wait(lambda:'ENTER' in open(D+'.txt').read(),50);d('spontaneous invitation:',ok);sys.exit()
    say('can i come in?');d('inside:',wait(inside,75));wait(lambda:not m(sy['direction']),6);v.run(1);v.shot(D+'1.png')
    if q=='phone': v.poke(0xe6c3,[1]);v.run(12);d('after ringing, character',hex(m(0x8f02)),hex(m(0x8d)),'inside',inside());v.shot(D+'2.png')
    if q=='ask': say('play the piano');v.run(6);d('character',hex(m(0x8f02)),hex(m(0x8d)),'inside',inside())
    if q=='cut':
        br.kill();d('out after the cut:',wait(lambda:not inside(),12));say('play the piano');v.run(5);v.shot(D+'2.png');d('alive without AI, character',hex(m(0x8f02)));br=bridge();d('restored on return:',wait(clean,25))
    else:
        if q!='normal': say('bye')
        d('left:',wait(lambda:not inside(),40));d('restored:',wait(clean,20))
    v.run(4);v.shot(D+'3.png');d('character',hex(m(0x8f02)),'dog',v.mem(0x46c,0x46f).hex(),'table pending:','table' in json.load(open(T+'/memory.json')))
finally: v.kill();br.kill()
