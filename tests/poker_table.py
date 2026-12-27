# poker_table.py N talk|quit|ask [language] : sits down to poker with the bridge, plays a hand, talks to the character and gets up. BRAIN=echo|claude
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import subprocess,tempfile
from lcp import *
from build import build
n=int(sys.argv[1]);mode=sys.argv[2];lang=(sys.argv+['en'])[3];P=6680+n;t0=time.time();d=tempfile.mkdtemp()+'/c.d64';build(out=d,language=lang)
br=subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain',os.environ.get('BRAIN','echo'),'--language',lang,'--port',str(P),'--save',tempfile.mkdtemp(),'--initiative','0','--news','none'],stdout=open(R+f'build/table{n}.txt','w'),stderr=subprocess.STDOUT);time.sleep(.7)
v=VM(['+warp','-drive8truedrive','-8',d,'-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],P+20)
F={1:0x20,3:0x28,5:0x30,7:0x18}
z=lambda a:v.mem(a,a)[0]
def say(t):
    for c in t: k=v.bp(0x8043);v.go(10);v.delbp(k);v.poke(0x30,[ord(c)]);v.run(.07)
def f(k): c=v.bp(0x8043);v.go(10);v.delbp(c);v.poke(0x32,[F[k]]);v.poke(0x8ec6,[0xff]);v.run(.1)
def snap(x): v.shot(R+f'build/table{n}{x}.png')
def wait(q,s=14):
    t=time.time()
    while time.time()-t<s:
        v.run(.1)
        if z(0xea) in q and not z(0xed): return z(0xea)
    print('NEVER CAME',q,hex(z(0xea)))
try:
    v.undump(R+'build/poker.vsf');v.resource('Acia1Enable',1);inject(v,lang)
    v.poke(0x334,[0]*12);v.poke(0x2cc,[0,0]);v.poke(0x2d3,[0]*8);v.poke(0xc00c,v.mem(0x222,0x222))
    t=time.time()
    while bytes(v.mem(0x8044,0x8045))==b'\x5b\3' and time.time()-t<20: v.run(.2)
    print('set up in',round(time.time()-t,1),'s',flush=True);v.run(8);snap(0)
    if bytes(v.mem(0x8044,0x8045))==b'\x5b\3': print('strip queue',v.mem(0x200,0x201).hex(),'end',z(0x222),'seen',z(0xc00c),'vars',v.mem(0x334,0x33f).hex(),v.mem(0x2d3,0x2da).hex(),'moving',z(0x423),'asked',z(0xfe),'8d',hex(z(0x8d)))
    f(1);wait((1,));v.run(.3)
    if mode=='talk':
        say('how is the game going, you look nervoux\x08s');snap(1);say('\r');v.run(6);snap(2)
        f(5);x=wait((5,6,16,20));k=0
        while x in(1,5,6,16,20) and k<5: f({5:3,20:1}.get(x,5));k+=1;x=wait((1,5,6,16,20,11,12,13,0))
        v.run(6);snap(3);print('end of the hand',hex(x or 255),'chips',v.mem(0x8ec9,0x8ece).hex(),flush=True)
    elif mode=='ask': say('play the piano\r')
    if mode=='talk': say('leave\r')
    if mode=='quit': f(7)
    t=time.time()
    while z(0x7d6)==0x79 and time.time()-t<25: v.run(.2)
    print('gets up' if z(0x7d6)!=0x79 else 'STILL SEATED','after',round(time.time()-t,1),'s',flush=True);u=[]
    for i in range(110 if mode=='ask' else 90):
        v.run(.3);a='%02x'%z(0x8f02)
        if not u or u[-1]!=a: u.append(a)
        if a=='4f': break
    snap(4);print('afterwards',u,'link',z(0x335),'thinking',z(0x2d5),round(time.time()-t0),'s')
finally: v.kill();br.kill()
