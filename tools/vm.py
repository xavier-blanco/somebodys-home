import socket,struct,subprocess,time,zlib,os,atexit,signal
def find_vice():
    import glob,shutil
    for c in [os.environ.get('VICE',''),shutil.which('x64sc') or '','/Applications/Vice/bin/x64sc',*sorted(glob.glob('/Applications/[Vv][Ii][Cc][Ee]*/bin/x64sc'),reverse=True),
              *[g for v in('ProgramFiles','LOCALAPPDATA','USERPROFILE') if os.environ.get(v) for g in glob.glob(os.environ[v]+'/**/GTK3VICE*/bin/x64sc.exe',recursive=v!='USERPROFILE')]]:
        if c and os.path.exists(c): return c
V=find_vice() or 'x64sc'
PAL=[(0,0,0),(255,255,255),(136,57,50),(103,182,189),(139,63,150),(85,160,73),(64,49,141),(191,206,114),(139,84,41),(87,66,0),(184,105,98),(80,80,80),(120,120,120),(148,224,137),(120,105,196),(159,159,159)]
class VM:
    def __init__(s,args,port=6510):
        with socket.socket() as t:
            if t.connect_ex(('127.0.0.1',port))==0: raise RuntimeError(f'port {port} busy')
        s.p=subprocess.Popen([V,'-default','+easyflashcrtwrite','-console','-sounddev','dummy','-warp','-binarymonitor','-binarymonitoraddress',f'ip4://127.0.0.1:{port}']+args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True);atexit.register(s.kill)
        for _ in range(100):
            try: s.s=socket.create_connection(('127.0.0.1',port),2);break
            except OSError: time.sleep(.1)
        s.s.settimeout(60);s.id=0
    def kill(s):
        try: os.killpg(s.p.pid,signal.SIGKILL) if os.name=='posix' else s.p.kill()
        except (ProcessLookupError,PermissionError): pass
    def rx(s,n):
        b=b''
        while len(b)<n:
            c=s.s.recv(n-len(b))
            if not c: raise EOFError
            b+=c
        return b
    def resp(s):
        h=s.rx(12);l,t,e,i=struct.unpack('<IBBI',h[2:]);return t,e,i,s.rx(l)
    def cmd(s,c,b=b''):
        s.id+=1;s.s.sendall(struct.pack('<BBIIB',2,2,len(b),s.id,c)+b)
        while 1:
            t,e,i,d=s.resp()
            if i==s.id:
                if e: raise RuntimeError(f'cmd {c:x} err {e:x}')
                return d
    def mem(s,a,b,bank=0,space=0): return s.cmd(1,struct.pack('<BHHBH',0,a,b,space,bank))[2:]
    def poke(s,a,d,bank=0): s.cmd(2,struct.pack('<BHHBH',0,a,a+len(d)-1,0,bank)+bytes(d))
    def banks(s):
        d=s.cmd(0x82);n=struct.unpack('<H',d[:2])[0];o=2;r={}
        for _ in range(n):
            z=d[o];i=struct.unpack('<H',d[o+1:o+3])[0];r[d[o+4:o+4+d[o+3]].decode()]=i;o+=z+1
        return r
    def bp(s,a,b=None,op=4,temp=0,stop=1): return struct.unpack('<I',s.cmd(0x12,struct.pack('<HHBBBB',a,b or a,stop,1,op,temp))[:4])[0]
    def delbp(s,n): s.cmd(0x13,struct.pack('<I',n))
    def regs(s):
        d=s.cmd(0x31,b'\0');n=struct.unpack('<H',d[:2])[0];o=2;r={}
        for _ in range(n): r[d[o+1]]=struct.unpack('<H',d[o+2:o+4])[0];o+=d[o]+1
        return dict(a=r.get(0),x=r.get(1),y=r.get(2),pc=r.get(3),sp=r.get(4),fl=r.get(5),lin=r.get(0x35),cyc=r.get(0x36),raw=r)
    def go(s,timeout=12):
        "runs until a breakpoint; returns PC"
        s.s.settimeout(timeout);s.id+=1;s.s.sendall(struct.pack('<BBIIB',2,2,0,s.id,0xaa))
        ready=False;pc=None                 # the stop may arrive before the response
        end=time.time()+timeout             # non-stopping checkpoints send notices endlessly: the socket timeout is not enough
        while not(ready and pc is not None):
            if time.time()>end: raise TimeoutError
            t,e,i,d=s.resp()
            if i==s.id: ready=True
            elif t==0x63: pc=None
            elif t==0x62: pc=struct.unpack('<H',d[:2])[0]
        return pc
    def keys(s,t): s.cmd(0x72,bytes([len(t)])+t)
    def joy(s,port,v): s.cmd(0xa2,struct.pack('<HH',port,v))
    def shot(s,fn=None):
        d=s.cmd(0x84,b'\1\0');fl=struct.unpack('<I',d[:4])[0];W,H,ox,oy,iw,ih,bpp=struct.unpack('<HHHHHHB',d[4:17])
        px=d[4+fl+0:] if 0 else d[17+4:] if len(d)-17-4==W*H else d[-W*H:]
        rows=[px[(oy+y)*W+ox:(oy+y)*W+ox+iw] for y in range(ih)]
        if fn: png(fn,rows)
        return rows
    def run(s,sec):
        s.cmd(0xaa);time.sleep(sec);return s.cmd(0x85)
    def quit(s):
        try:s.cmd(0xbb)
        except Exception:pass
        s.p.wait(10)
def png(fn,rows,scale=1):
    w,h=len(rows[0]),len(rows);raw=b''.join(b'\0'+bytes(r) for r in rows)
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(fn,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,3,0,0,0))+ch(b'PLTE',bytes(sum((list(p) for p in PAL),[])))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
