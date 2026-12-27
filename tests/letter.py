# watches how a letter gets written: which files are loaded, who prints
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import shutil
from lcp import *
d=R+'build/t7.d64';shutil.copy(R+'build/test.d64',d);v=VM(['-drive8truedrive','-8',d],6547);v.undump(R+'build/home.vsf');v.run(.3)
i=v.mem(0x3870,0x3870)[0];v.poke(0x3872+i,[0x16]);v.poke(0x3871,[i]);v.poke(0x3870,[(i+1)&15]);v.poke(0x9fd,[8]);k=0
for n in range(26):
    v.run(.7);a=v.mem(0x8f02,0x8f02)[0]
    if a==0x16 or k: v.shot(R+f'build/le_{k:02d}.png');print(n,hex(a),v.mem(0x8d,0x8d).hex(),v.mem(0x98,0x98).hex(),'8000:',v.mem(0x8000,0x8005).hex(),'8100:',v.mem(0x8100,0x8103).hex(),'0202:',v.mem(0x200,0x201).hex());k+=1
    if k==12: open(R+'build/letter.bin','wb').write(v.ram())
    if k>=20: break
v.kill()
