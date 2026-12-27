# restarts the bridge halfway through a game: does the original game come back, and then the connection?
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import subprocess,tempfile
from lcp import *
P=6650;arg=[sys.executable,'-u',R+'bridge/bridge.py','--brain','echo','--port',str(P),'--save',tempfile.mkdtemp()]
sym={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/ai.sym') if '= $' in l};e=lambda:v.mem(sym['present'],sym['link']).hex()+' '+v.mem(sym['waiting'],sym['timeout2']).hex()
br=subprocess.Popen(arg);time.sleep(.5)
v=VM(['+warp','-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],6590)
try:
    v.undump(R+'build/home.vsf');v.resource('Acia1Enable',1);inject(v)
    v.run(3);print('with bridge',e());v.shot(R+'build/re1.png');br.kill();br.wait()
    for i in range(7): v.run(2);print('without bridge',(i+1)*2,'s',e(),flush=True)
    v.shot(R+'build/re2.png');br=subprocess.Popen(arg)
    for i in range(10):
        v.run(2);print('bridge back',(i+1)*2,'s',e(),flush=True)
        if e()[:4]=='0106': break
    v.shot(R+'build/re3.png')
finally: v.kill();br.kill()
