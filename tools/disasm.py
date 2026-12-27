import sys
from dis6502 import one
# disasm.py ram a-b ... : annotated listing; "=xxxx" lists references to an address
m=open(sys.argv[1],'rb').read()
for r in sys.argv[2:]:
    if r[0]=='=':
        t=int(r[1:],16);print(r,[f'{a:04x}:{one(m,a)[1]}' for a in range(0x300,0xfffd) if m[a+1]|m[a+2]<<8==t and one(m,a)[0]==3 and one(m,a)[1] in 'lda ldx ldy sta stx sty jsr jmp inc dec cmp cpx cpy bit ora and adc sbc asl lsr rol ror eor'.split()]);continue
    a,b=(int(x,16) for x in r.split('-'))
    while a<b: n,_,_,_,t=one(m,a);print(f'{a:04x} {t}');a+=n
    print('--')
