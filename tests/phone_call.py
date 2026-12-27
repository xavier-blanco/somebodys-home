# phone_call.py N ask|rings|cut : the phone conversation (simulated AI; BRAIN=claude for the real one): is it heard in full, and do they hang up at the end?
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import subprocess,tempfile,shutil
from lcp import *
n=int(sys.argv[1]);mode=sys.argv[2];P=6640+n;c=tempfile.mkdtemp();d=c+'/c.d64';shutil.copy(R+'build/lcp-ai.d64',d)
br=subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain',os.environ.get('BRAIN','echo'),'--port',str(P),'--save',c,'--initiative',str(6 if mode=='rings' else 0),'--news','none']);time.sleep(.7)
v=VM(['+warp','-drive8truedrive','-8',d,'-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],P+20)
def say(t):
    for x in t: k=v.bp(0x4573);v.go(10);v.delbp(k);v.poke(0x30,[ord(x)]);v.run(.06)
try:
    v.undump(R+'build/home.vsf');v.resource('Acia1Enable',1);inject(v);v.run(2);t0=time.time()
    if mode=='rings': v.run(12);v.poke(0xe6c3,[0xff])
    else: say('phone someone\r')
    u=None;f=0
    while time.time()-t0<float(os.environ.get('T','85')):
        v.run(.5);a=v.mem(0x8f02,0x8f02)[0];p=v.mem(0x8d,0x8d)[0];e=(a,p if a==0x19 else 0)
        if e!=u: print(f'   {time.time()-t0:4.0f} s  activity %02x step %02x  hold %02x'%(a,p,v.mem(0x33f,0x33f)[0]),flush=True);u=e
        if a==0x19 and p==9:
            f+=1
            if f in(12,26,44): v.shot(R+f'build/call{n}_{f}.png')
            if f==20 and mode=='cut': say('who are you talking to?\r')
        elif f>5 and a!=0x19 and time.time()-t0>60: break
finally: v.kill();br.kill()
