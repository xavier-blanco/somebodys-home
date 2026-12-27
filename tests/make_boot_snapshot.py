# from build/test.d64 (a copy of the original disk) to build/house.vsf: name and date typed in, character on the way
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import time
from lcp import *
v=VM(['-drive8truedrive','-autostart',R+'build/test.d64'],6521)
n=v.bp(0xc989);print(hex(v.go(40)));v.delbp(n)
i=0
def snap(t):
    global i
    v.run(t);v.shot(R+f'build/b{i:02d}.png');print(i,hex(v.regs()['pc']),flush=True);i+=1
for t in ('ADA TESTER\r','261286','0930','P'):
    try: v.type_text(t)
    except Exception as e: print('failed',t,repr(e)); break
    snap(1)
for t in (3,4,5,5,6,6): snap(t)
v.dump(R+'build/house.vsf');open(R+'build/house.bin','wb').write(v.ram());v.quit()
