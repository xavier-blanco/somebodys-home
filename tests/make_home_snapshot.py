# from build/house.vsf to build/home.vsf: the character already living there
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
from lcp import *
import time
v=VM(['-drive8truedrive','-8',R+'build/test.d64'],6541);v.undump(R+'build/house.vsf')
t=time.time();prev=None
while time.time()-t<50:
    v.run(1.5);e=(v.mem(0x423,0x423)[0],v.mem(0x8f02,0x8f05).hex(),v.mem(0x9fd,0x9fd)[0])
    if e!=prev: print(round(time.time()-t),'0423=%d 8f02=%s 09fd=%d'%e,flush=True);prev=e
    if e[0]==0: break
v.shot(R+'build/home.png');v.dump(R+'build/home.vsf');open(R+'build/home.bin','wb').write(v.ram())
print(v.mem(0x400,0x4d0).hex());v.quit()
