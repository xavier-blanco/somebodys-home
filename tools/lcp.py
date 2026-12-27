import struct,time
from vm import VM as _VM
import os
from build import KEYCODES
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(os.sep,'/')+'/'
class VM(_VM):
    def dump(s,f): s.cmd(0x41,bytes([1,1,len(f)])+f.encode())
    def undump(s,f): s.cmd(0x42,bytes([len(f)])+f.encode())
    def ram(s): return s.mem(0,0xffff,s.banks()['ram'])
    def type_text(s,txt,bp=0xc989,zp=0x15):
        "feeds keys into the reading routine of the opening menu"
        n=s.bp(bp)
        for c in txt:
            s.go(20); s.poke(zp,[ord(c)])
        s.delbp(n)
    def resource(s,n,x): s.cmd(0x52,bytes([1,len(n)])+n.encode()+bytes([4])+struct.pack('<I',x))

FKEY={1:0x20,3:0x28,5:0x30,7:0x18}      # position in the keyboard matrix
def press(v,index,seconds=.12):
    "holds a key down: only the reading of the chip ($dc01) is replaced; the keyboard routine finds the key in the matrix by itself"
    code=open(R+'compiled/keyboard.bin','rb').read();a,b=[0x689+i for i in range(len(code)-2) if code[i:i+3]==b'\xad\x01\xdc']
    v.poke(0x100,[0x98,0x29,7,0xc9,index&7,0xf0,3,0xa9,0xff,0x60,0xa9,255^1<<(index>>3),0x60])      # bottom of the stack, never reached
    v.poke(b,[0x20,0,1]);v.poke(a,[0xa9,0xfe,0xea]);v.run(seconds)
    v.poke(a,[0xad,1,0xdc]);v.poke(b,[0xad,1,0xdc]);v.run(.05)
def inject(v,poker=None):
    "puts the current version of the extension in memory (the snapshots in build/ are older)"
    v.poke(0xcbd9,open(R+'compiled/ai.bin','rb').read());b=open(R+'compiled/lines.bin','rb').read()
    sy={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/lines.sym') if '= $' in l}
    for a,f in((0x5bef,sy['end1']),(0x7f78,sy['end2'])): v.poke(a,b[a-0x5bef:f-0x5bef])
    v.poke(0x458d,[0x20,sy['accepts']&255,sy['accepts']>>8,0xb0,0x4e]);v.poke(0x45c9,[sy['paint']&255,sy['paint']>>8]);v.poke(0x5c00+3*40+37,[0x61,0x61])
    t={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/keyboard.sym') if '= $' in l}
    v.poke(0x689,open(R+'compiled/keyboard.bin','rb').read());v.poke(0x8e4,[0x20,t['poll']&255,t['poll']>>8]);v.poke(0xa12,[0xea]*3);[v.poke(0x756+i,[c]) for i,c in KEYCODES.items()]
    v.poke(0x4573,bytes.fromhex('add6070d2e500dc30ad062a530ea'))
    d=next(int(l.split('$')[1],16) for l in open(R+'compiled/ai.sym') if l.split()[0]=='dictate');v.poke(0x516c,[0x20,d&255,d>>8])
    v.poke(0xc001,[0,0xcc])
    if poker:
        import sys;sys.path.insert(0,R+'bridge');from poker import patches
        for a,x in patches(poker): v.poke(a,x)
# activities each action goes through (tests)
DOES={'fireplace':(7,),'play_record':(9,0x76),'tidy_up':(0x13,),'use_computer':(0x14,),'play_piano':(0x15,0x4f),'write_letter':(0x16,),'brush_teeth':(0x1c,0x6f,0x70,0x71),'drink_water':(0x1d,),'feed_dog':(0x22,),
 'watch_tv':(5,),'eat':(0x4a,0x20,0x2b,0x3c),'sit_by_the_fire':(6,),'read':(0x18,),'exercise':(0x1b,),'phone_someone':(0x19,),'shower':(3,0x66),'use_toilet':(4,0x50,0x51,0x52),'go_out':(0x0e,0x60,0x61),'check_filing_cabinet':(0x17,),
 'check_wardrobe':(0x0d,0x5c),'change_clothes':(0x6b,0x5d,0x5e,0x5f,0x68,0x56),'play_poker':(0x7e,)}
