# easy care: starting ill, starving and with an empty pantry, everything must recover and stay so. easy_care.py [off]
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import subprocess,tempfile,time
from lcp import *
from play import free_port
off='off' in sys.argv;P=free_port()
br=subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain','echo','--port',str(P),'--save',tempfile.mkdtemp(),'--news','none','--initiative','99',*([] if off else ['--easy-care'])],stdout=subprocess.DEVNULL,env={**os.environ,'CARE_SECONDS':'1'});time.sleep(.6)
v=VM(['-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],free_port());z=lambda a:v.mem(a,a)[0]
try:
    v.undump(R+'build/home.vsf');v.resource('Acia1Enable',1);inject(v)
    for a,x in((0x3ef6,0),(0x3551,0),(0x419,3),(0x416,3),(0x40d,2),(0x40f,1),(0x40e,1),(0xd026,5)): v.poke(a,[x])
    t=time.time();worst=0;last=None
    while time.time()-t<50:
        v.run(.4);s=dict(link=z(0x335),food=z(0x3ef6),water=z(0x3551),hunger=z(0x419),thirst=z(0x416),sick=z(0x40d),skin=z(0xd026)&15)
        if time.time()-t>30: worst=max(worst,s['sick'])
        if s!=last: print(round(time.time()-t),s,flush=True);last=s
    ok=s['food']>=5 and s['water']>=5 and s['hunger']<3 and s['thirst']<3 and not worst and s['skin']==10
    print('RECOVERED' if ok else 'NOT recovered',' worst illness after 30 s:',worst)
finally: v.kill();br.kill()
