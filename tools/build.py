# original/LCP0.D64 + src/ai.asm -> build/lcp-ai.d64 (extends .WORD and touches up the book and the font)
# build(base,out) also updates a disk with a saved game: it keeps everything else
import subprocess,sys
import os,shutil
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(os.sep,'/')+'/'
sys.path.insert(0,R+'bridge')
import poker
spt=lambda t:21 if t<18 else 19 if t<25 else 18 if t<31 else 17
off=lambda t,s:(sum(spt(i) for i in range(1,t))+s)*256
GLYPHS={'á':('#','0520400070f090f0'),'é':('<','05204000f0f080f0'),'í':('>','0320400040404040'),'ó':('^','05204000f09090f0'),'ú':('_','05204000909090f0'),
 'ñ':('\\','0550a000f0909090'),'ü':('[','05009000909090f0'),'¿':('@','0620002040888870'),'¡':(']','0280008080808080')}     # characters the game does not use
LETTERS={'A':'01110 10001 10001 11111 10001 10001','I':'111 010 010 010 010 111','.':'0 0 0 0 0 1',' ':'00 00 00 00 00 00','R':'11110 10001 11110 10100 10010 10001',
 'E':'11111 10000 11110 10000 10000 11111','S':'01111 10000 01110 00001 00001 11110','C':'01111 10000 10000 10000 10000 01111','H':'10001 10001 11111 10001 10001 10001',
 'P':'11110 10001 10001 11110 10000 10000','O':'01110 10001 10001 10001 10001 01110','J':'00111 00010 00010 00010 10010 01100','T':'11111 00100 00100 00100 00100 00100'}
SIGNATURE=['#.#.##..#...............','#.#.#.#.#..##.##...#..#.','.#..##..#.#.#.#.#.#..#.#','#.#.#.#.#.#.#.#.#.#..#.#','#.#.##..#..##.#.#..#..#.','...#....................','........................','........................']
symbols=lambda n:{l.split()[0]:int(x[1:],16) if x[0]=='$' else int(x) for l in open(R+f'compiled/{n}.sym') for x in[l.split('=')[-1].strip()] if x.lstrip('$').isalnum() and (x[0]=='$' or x.isdigit())}
def book(d,files,language='en'):
    "sign, signature, loading notice and Spanish characters: same bytes in the same places, so repeating it changes nothing"
    def put(name,pos,data):
        chain=files[name]
        for i,x in enumerate(data): t,s=chain[(pos+2+i)//254];d[off(t,s)+2+(pos+2+i)%254]=x
    rows=['']*6
    for c in 'A.I. RESEARCH PROJECT':
        for y,b in enumerate(LETTERS[c].split()): rows[y]+=b+'0'
    n=(len(rows[0])+7)//8;gap=(n*8-len(rows[0]))//2;rows=['0'*(n*8)]+[('0'*gap+f).ljust(n*8,'0') for f in rows]+['0'*(n*8)]
    cells=[*range(0x56,0x66),0x9f];used=cells[:n];sig=cells[-3:];assert n+3<=len(cells),n     # $d4 looks free but it is the cursor
    for i,k in enumerate(used): put('LIL',0x800+k*8,[int(f[i*8:i*8+8],2)^255 for f in rows])       # white with the lettering in the paper colour
    left=(17-n)//2;put('LIL',0x400+7*40+9,[0x34]*left+used+[0x34]*(17-n-left));put('LIL',7*40+9,[1]*17)
    for i,k in enumerate(sig): put('LIL',0x800+k*8,[int(f[i*8:i*8+8].replace('#','1').replace('.','0'),2) for f in SIGNATURE])
    put('LIL',0x400+21*40+23,sig);put('LIL',21*40+23,[7]*3)
    put('AB',0x1c6,[0xea]*10)                                                      # the name prompt makes room...
    put('AB',0x6c1,b'\3LOAD/CARGA: 2 MINUTES\xff');put('AB',0x41c,[0xa2,1,0x20,0x48,0xc6,0x60])   # ...for the notice, after the time
    put('AB',0xbc,[0xea]*3)                                                         # and it must not be erased when loading starts
    dictate=symbols('ai')['dictate']
    put('PET1',0x4e2c,[0x20,dictate&255,dictate>>8])                                    # $516c: letters are dictated by the AI (used to be jsr $5584)
    lin=symbols('lines');code=open(R+'compiled/lines.bin','rb').read();chunk=lambda a,b:code[a-0x5bef:b-0x5bef]    # multi-line phrases, countdown and "AI"
    assert lin['light']==0x7f78
    put('PET1',0x5bef-0x340,chunk(0x5bef,lin['end1']));put('P1',0x2378,chunk(0x7f78,lin['end2']))
    put('P1',3*40+37,[0x61,0x61])                                                   # the corner of the sky allows white
    put('PET1',0x424d,[0x20,lin['accepts']&255,lin['accepts']>>8,0xb0,0x4e]);put('PET1',0x4289,[lin['paint']&255,lin['paint']>>8])
    put('PET1',0x4573-0x340,bytes.fromhex('add6070d2e500dc30ad062a530ea'))                   # keys wait while a character is being erased: in 1985 a letter typed right then was lost
    kb=symbols('keyboard');put('PET1',0x689-0x340,open(R+'compiled/keyboard.bin','rb').read())    # the keyboard, by interrupt
    put('PET1',0x8e4-0x340,[0x20,kb['poll']&255,kb['poll']>>8]);put('PET1',0xa12-0x340,[0xea]*3)
    for i,c in KEYCODES.items(): put('PET1',0x756-0x340+i,[c])
    for a,x in poker.patches(language): put('Poker',a-0x8000,x)                         # poker texts and chat
    for c,g in GLYPHS.values(): put('PET3',0x1000+(ord(c)-32)*8,bytes.fromhex(g))
KEYCODES={24:0,32:0,40:0,48:0,63:0x21}     # keys $5c. F7, F1, F3 and F5 type nothing (0) but must reach $32: poker reads them there. $21: ignored key
FINGERPRINTS={('WORD',0):('4c4cc0','4c00cc'),('AB',0xbc):('990f5e','eaeaea'),('PET1',0x424d):('ae5600','20'),('PET1',0x4e2c):('208455','20')}
def read(d,chain,pos,n): return bytes(d[off(*chain[(pos+2+i)//254])+2+(pos+2+i)%254] for i in range(n))
def check(d,files):
    "it must be the edition I know, original or already extended; otherwise, better not touch anything"
    for (n,pos),v in FINGERPRINTS.items():
        if n not in files or not read(d,files[n],pos,3).hex().startswith(v): raise SystemExit('This disk is not the edition of Little Computer People I know (the American Activision one on disk, game side). I have not touched it.')
def build(base=R+'original/LCP0.D64',out=R+'build/lcp-ai.d64',language='en'):
    sources=[R+f'src/{n}.asm' for n in('ai','lines','keyboard','table','visit')];built=[R+f'compiled/{n}.{x}' for n in('ai','lines','keyboard','table','visit') for x in('bin','sym')]
    if shutil.which('64tass') and (not all(map(os.path.exists,built)) or max(map(os.path.getmtime,sources))>min(map(os.path.getmtime,built))):    # otherwise, what is already compiled will do
        subprocess.run(['64tass','-q','--nostart','-o',R+'compiled/table.bin','-l',R+'compiled/table.sym',R+'src/table.asm'],check=True)
        subprocess.run(['64tass','-q','--nostart','-o',R+'compiled/visit.bin','-l',R+'compiled/visit.sym',R+'src/visit.asm'],check=True)
        subprocess.run(['64tass','-q','--nostart','-o',R+'compiled/keyboard.bin','-l',R+'compiled/keyboard.sym',R+'src/keyboard.asm'],check=True)
        subprocess.run(['64tass','-q','--long-branch','--nostart','-o',R+'compiled/ai.bin','-l',R+'compiled/ai.sym',R+'src/ai.asm'],check=True)
        sy=symbols('ai')
        subprocess.run(['64tass','-q','--nostart',*[x for n in('link','digit','length') for x in('-D',f'{n}=${sy[n]:x}')],'-o',R+'compiled/lines.bin','-l',R+'compiled/lines.sym',R+'src/lines.asm'],check=True)
    ext=open(R+'compiled/ai.bin','rb').read();d=bytearray(open(base,'rb').read())
    t,s=18,1;entry=None;files={}
    while t:
        o=off(t,s)
        for i in range(0,256,32):
            n=bytes(c&127 for c in d[o+i+5:o+i+21] if c!=0xa0).strip(b'.').decode()
            if n.endswith('WORD'): entry=o+i
            if d[o+i+2]:
                l=[];x,y=d[o+i+3],d[o+i+4]
                while x: l.append((x,y));q=off(x,y);x,y=d[q],d[q+1]
                files[''.join(c for c in n if c.isalnum())]=l
        t,s=d[o],d[o+1]
    if not entry: files={}
    check(d,files);book(d,files,language);chain=[];data=b'';t,s=d[entry+3],d[entry+4]
    while t:
        o=off(t,s);chain.append((t,s));data+=d[o+2:o+256 if d[o] else o+d[o+1]+1];t,s=d[o],d[o+1]
    assert data[:3]==b'\x00\xc0\x4c' and data[3:5] in(b'\x4c\xc0',b'\x00\xcc'),data[:5].hex()
    n=bytearray(data[:0xbdb]);n[3:5]=b'\x00\xcc';n+=ext
    bam=off(18,0)
    while len(chain)*254<len(n):
        for t in [*range(17,0,-1),*range(19,36)]:
            l=[s for s in range(spt(t)) if d[bam+4*t+1+s//8]>>(s%8)&1]
            if l: break
        else: raise SystemExit('disk full')
        s=l[0];d[bam+4*t]-=1;d[bam+4*t+1+s//8]&=~(1<<(s%8))&255;chain.append((t,s))
    for i,(t,s) in enumerate(chain):
        b=n[i*254:i*254+254];l=chain[i+1] if (i+1)*254<len(n) else (0,len(b)+1)
        d[off(t,s):off(t,s)+256]=bytes(l)+b+bytes(254-len(b))
    d[entry+30]=len(chain)
    open(out,'wb').write(d);print(f'{out}: extension of {len(ext)} bytes, .WORD takes {len(chain)} blocks ({chain[13:]})')
if __name__=='__main__': build()
