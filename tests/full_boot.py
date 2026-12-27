# real boot from build/lcp-ai.d64 all the way to chatting, without snapshots: full_boot.py N brain "phrase"
# (accelerated boot; once moved in, it switches to real speed in another VICE)
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import shutil,subprocess,tempfile
from lcp import *
n=int(sys.argv[1]);brain,phrase=sys.argv[2:4];P=6600+n;d=R+f'build/t{n}.d64';shutil.copy(R+'build/lcp-ai.d64',d)
sym={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/ai.sym') if '= $' in l};t0=time.time()
br=subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain',brain,'--port',str(P),'--news','none','--save',tempfile.mkdtemp()]);time.sleep(.5)
v=VM(['-drive8truedrive','-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400','-autostart',d],6540+n)
try:
    k=v.bp(0xc989);v.go(40);v.delbp(k)
    for t in ('ADA TESTER\r','261286','0930','P'): v.type_text(t);v.run(1)
    v.run(8)
    while v.mem(0x423,0x423)[0]: v.run(1)
    b=open(R+'compiled/ai.bin','rb').read();m=v.mem(0xcbd9,0xcbd9+len(b)-1)
    print('moved in',round(time.time()-t0),'s; bytes changed since loading (2 counters at most):',sum(x!=y for x,y in zip(m,b)),'hook',v.mem(0xc000,0xc002).hex(),flush=True)
    f=R+f'build/ai{n}.vsf';v.dump(f);v.kill()
    v=VM(['+warp','-drive8truedrive','-8',d,'-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],6560+n)
    v.undump(f);v.run(16);print('SwiftLink and link',v.mem(sym['present'],sym['link']).hex(),flush=True)
    for c in phrase+'\r':
        k=v.bp(0x4573);v.go(10);v.delbp(k);v.poke(0x30,[ord(c)]);v.run(.09)
    for i in range(6): v.run(3);v.shot(R+f'build/ch{n}_{i}.png')
finally: v.kill();br.terminate()
