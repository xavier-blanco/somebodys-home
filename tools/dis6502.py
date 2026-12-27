import sys
M="brk ora kil slo nop ora asl slo php ora asl anc nop ora asl slo bpl ora kil slo nop ora asl slo clc ora nop slo nop ora asl slo jsr and kil rla bit and rol rla plp and rol anc bit and rol rla bmi and kil rla nop and rol rla sec and nop rla nop and rol rla rti eor kil sre nop eor lsr sre pha eor lsr alr jmp eor lsr sre bvc eor kil sre nop eor lsr sre cli eor nop sre nop eor lsr sre rts adc kil rra nop adc ror rra pla adc ror arr jmp adc ror rra bvs adc kil rra nop adc ror rra sei adc nop rra nop adc ror rra nop sta nop sax sty sta stx sax dey nop txa xaa sty sta stx sax bcc sta kil ahx sty sta stx sax tya sta txs tas shy sta shx ahx ldy lda ldx lax ldy lda ldx lax tay lda tax lax ldy lda ldx lax bcs lda kil lax ldy lda ldx lax clv lda tsx las ldy lda ldx lax cpy cmp nop dcp cpy cmp dec dcp iny cmp dex axs cpy cmp dec dcp bne cmp kil dcp nop cmp dec dcp cld cmp nop dcp nop cmp dec dcp cpx sbc nop isc cpx sbc inc isc inx sbc nop sbc cpx sbc inc isc beq sbc kil isc nop sbc inc isc sed sbc nop isc nop sbc inc isc".split()
def mode(o):
    l=o&31
    if o==0x20:return'abs'
    if o==0x6c:return'ind'
    if o in(0,0x40,0x60):return'imp'
    if l in(0,2,9,0xb):return'imm'
    return {1:'izx',3:'izx',4:'zp',5:'zp',6:'zp',7:'zp',8:'imp',0xa:'imp',0xc:'abs',0xd:'abs',0xe:'abs',0xf:'abs',0x10:'rel',0x11:'izy',0x13:'izy',0x12:'imp',0x14:'zpx',0x15:'zpx',0x16:'zpy' if o in(0x96,0xb6)else'zpx',0x17:'zpy' if o in(0x97,0xb7)else'zpx',0x18:'imp',0x1a:'imp',0x19:'aby',0x1b:'aby',0x1c:'abx',0x1d:'abx',0x1e:'aby' if o in(0x9e,0xbe)else'abx',0x1f:'aby' if o in(0x9f,0xbf)else'abx'}[l]
L=dict(imp=1,imm=2,zp=2,zpx=2,zpy=2,izx=2,izy=2,rel=2,abs=3,abx=3,aby=3,ind=3)
F=dict(imp='',imm='#$%02x',zp='$%02x',zpx='$%02x,x',zpy='$%02x,y',izx='($%02x,x)',izy='($%02x),y',rel='$%04x',abs='$%04x',abx='$%04x,x',aby='$%04x,y',ind='($%04x)')
def one(m,a):
    o=m[a];md=mode(o);n=L[md];v=None
    if n==2:v=m[(a+1)&0xffff]
    if n==3:v=m[a+1&0xffff]|m[a+2&0xffff]<<8
    if md=='rel':v=(a+2+(v^128)-128)&0xffff
    return n,M[o],md,v,M[o]+' '+(F[md]%v if v is not None else '')
def dis(m,a,b):
    while a<b:
        n,_,_,_,t=one(m,a);print('%04x  %-9s %s'%(a,m[a:a+n].hex(' '),t));a+=n
if __name__=='__main__':
    m=open(sys.argv[1],'rb').read()
    for r in sys.argv[2:]:
        a,b=(int(x,16) for x in r.split('-'));dis(m,a,b);print()
