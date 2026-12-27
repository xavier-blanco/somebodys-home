# real C64 mode without a C64: VICE + a modem like the Ultimate's (echo in command mode, incoming calls without RING). ultimate.py FOLDER [brain]
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import asyncio,subprocess,threading
from lcp import *
import play as j
c=sys.argv[1]+'/';brain=sys.argv[2] if len(sys.argv)>2 else 'echo';A,B=j.free_port(),j.free_port();j.CHIP[-3]=f'127.0.0.1:{A}'
class Modem:
    chip=None;net=None
    async def c64(s,rd,wr):
        s.chip=wr
        while b:=await rd.read(64):
            if s.net: s.net.write(b)
            else: wr.write(b)                                  # local echo
    async def call(s,rd,wr):
        wr.write(b'Welcome to the Modem Emulation Layer of the Ultimate!\n');s.net=wr
        while b:=await rd.read(512): await asyncio.sleep(.02);s.chip and s.chip.write(b)
        s.net=None;s.chip and s.chip.write(b'\rNO CARRIER\r')
    async def main(s): await asyncio.start_server(s.c64,'127.0.0.1',A);await asyncio.start_server(s.call,'127.0.0.1',B);await asyncio.Event().wait()
threading.Thread(target=lambda:asyncio.run(Modem().main()),daemon=True).start();time.sleep(.3)
d=c+'house.d64';j.build(d if os.path.exists(d) else R+'original/LCP0.D64',c+'n.d64');os.replace(c+'n.d64',d)
j.prepare(c+'house.d64',c+'a.vsf')
call=lambda:subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain',brain,'--call',f'127.0.0.1:{B}','--save',c])
v=VM(['+warp',*j.CHIP,'-8',c+'house.d64'],j.free_port());p=None;e=lambda:v.mem(0x335,0x335)[0]
try:
    v.undump(c+'a.vsf');v.resource('Acia1Enable',1);v.run(4);print('no call, link',e(),flush=True)
    p=call();v.run(6);print('with call, link',e(),flush=True)
    for ch in 'hello! how was your day?\r':
        k=v.bp(0x4573);v.go(10);v.delbp(k);v.poke(0x30,[ord(ch)]);v.run(.05)
    v.run(9);v.shot(c+'u1.png');p.kill();p.wait();v.run(3);v.shot(c+'u2.png');p=call();v.run(6);print('second call, link',e(),flush=True);v.shot(c+'u3.png')
finally: v.kill();p and p.kill()
