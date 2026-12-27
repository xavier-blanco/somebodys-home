# window.py FOLDER PORT SECONDS [letter] : tests the launcher WITH a window (the binary monitor only watches): speed, link and poker from the disk
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import subprocess,socket,time
from lcp import VM as B,R
from play import free_port
P=free_port();c,port=sys.argv[1:3];t0=time.time()
j=subprocess.Popen([sys.executable,'-u',R+'tools/play.py','-sounddev','dummy','-binarymonitor','-binarymonitoraddress',f'ip4://127.0.0.1:{P}'],env={**os.environ,'SAVE':c,'PORT':port,'NAME':'TESTER','BRAIN':'echo'},start_new_session=True)
class V(B):
    def __init__(s):
        while time.time()-t0<70:
            try: s.s=socket.create_connection(('127.0.0.1',P),2);break
            except OSError: time.sleep(.3)
        s.s.settimeout(20);s.id=0
v=V();print('window open after',round(time.time()-t0),'s',flush=True);v.run(4)
sym={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/ai.sym') if '= $' in l}
x=v.mem(0x2b,0x2b)[0];v.run(1);print('frames per second',(v.mem(0x2b,0x2b)[0]-x)&255,'link',v.mem(sym['present'],sym['link']).hex(),flush=True)
letter=len(sys.argv)>4
def say(t):
    for ch in t:
        k=v.bp(0x4573);v.go(10);v.delbp(k);v.poke(0x30,[ord(ch)]);v.run(.09)
done=(lambda:v.mem(0x8f02,0x8f02)[0]==0x16 and v.mem(0x8d,0x8d)[0]==0x1c) if letter else (lambda:v.mem(0x7d6,0x7d6)[0]==0x79)
v.poke(0x416,[0]);v.poke(0x419,[0])       # thirsty or hungry, they leave the table for a while
say('write a letter\r' if letter else 'shall we play poker\r')
ok=False
while time.time()-t0<float(sys.argv[3]) and not ok: v.run(1);ok=done()
v.run(14 if letter else 3);v.shot(c+'/shot.png');print('letter' if letter else 'poker','under way:',ok,round(time.time()-t0),'s',flush=True)
if not letter:
    b=lambda:bytes(v.mem(0x8044,0x8045));t=time.time()
    while b()==b'\x5b\3' and time.time()-t<15: v.run(.3)
    print('table set up:',b()!=b'\x5b\3',round(time.time()-t,1),'s',bytes(v.mem(0x8919,0x8920)),flush=True);v.run(7);v.shot(c+'/shot.png')
    k=v.bp(0x8043);v.go(18);v.delbp(k);v.poke(0x32,[0x18]);v.poke(0x8ec6,[0xff]);v.run(.5);t=time.time();u=[]      # F7
    while time.time()-t<22:
        v.run(.5);a='%02x/%02x'%(v.mem(0x8f02,0x8f02)[0],v.mem(0x8d,0x8d)[0])
        if not u or u[-1]!=a: u.append(a)
        if a[:2]!='7e': break
    v.shot(c+'/shot2.png');print('got up:',u,round(time.time()-t),'s','link',v.mem(0x335,0x335)[0],flush=True)
v.cmd(0xbb);j.wait(15);print('all closed',flush=True)
