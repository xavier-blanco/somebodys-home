# ai_player.py SEED SECONDS [save]: a tireless player. Lives with the character in a fast emulator (simulated AI), types all sorts of things at the worst
# moments, and checks after every step that nothing broke. The same seed plays the same script. Prints one line per problem; exit code 1 if there are any.
import os,sys;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in('tools','bridge')]
import collections,random,re,subprocess,tempfile,threading
from lcp import *
from build import build
from play import free_port
from bridge import ACTIONS
seed,seconds=int(sys.argv[1]),float(sys.argv[2]);rnd=random.Random(seed);T=tempfile.mkdtemp();os.chdir(T);D=R+f'build/player_{seed}';t0=time.time()
symbols=lambda n:{l.split()[0]:int(l.split('$')[1],16) for l in open(R+f'compiled/{n}.sym') if '= $' in l}
A=symbols('ai');P=free_port();LOG=D+'.txt';open(LOG,'w').close()
def start_bridge(): return subprocess.Popen([sys.executable,'-u',R+'bridge/bridge.py','--brain','echo','--port',str(P),'--save',T,'--news','none','--initiative','0.4'],stdout=open(LOG,'a'),stderr=subprocess.STDOUT,env={**os.environ,'ECHO_DELAY':str(rnd.choice([.05,.3,1.5])),'VISIT_SECONDS':'15'})
DOES={'fireplace':(7,),'play_record':(9,0x76),'tidy_up':(0x13,),'use_computer':(0x14,),'play_piano':(0x15,0x4f),'write_letter':(0x16,),'brush_teeth':(0x1c,0x6f,0x70,0x71),'drink_water':(0x1d,),'feed_dog':(0x22,),
 'watch_tv':(5,),'eat':(0x4a,0x20,0x2b,0x3c),'sit_by_the_fire':(6,),'read':(0x18,),'exercise':(0x1b,),'phone_someone':(0x19,),'shower':(3,0x66),'use_toilet':(4,0x50,0x51,0x52),'go_out':(0x0e,0x60,0x61),'check_filing_cabinet':(0x17,),
 'check_wardrobe':(0x0d,0x5c),'change_clothes':(0x6b,0x5d,0x5e,0x5f,0x68,0x56),'play_poker':(0x7e,)}
CHAT=['hello','how are you today?','what do you think of modern computers?','1 2 3 testing','a','i had a really long day at work and then the train was late, so tell me something nice please','supercalifragilisticexpialidocioussupercalifragilistic',
 'you are handsome','can i come in?','bye','leave','!!!','? what','  spaces   everywhere  ','why? because: yes/no; (maybe) "quoted" 100%','x'*150]
problems=collections.Counter();step='start';history=collections.deque(maxlen=14)
def problem(kind,detail=''):
    problems[kind]+=1
    if problems[kind]<=3:
        print(f'[{seed}] {time.time()-t0:5.0f}s {kind}: {detail} | after: {" > ".join(list(history)[-5:])}',flush=True)
        try: v.shot(f'{D}_{kind.replace(" ","_")}{problems[kind]}.png')
        except Exception: pass
br=start_bridge();time.sleep(.6);disk=T+'/c.d64';build(out=disk,language='en')
v=VM(['-drive8truedrive','-8',disk,'-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{P}','-rsdev1baud','38400'],free_port())
m=lambda a:v.mem(a,a)[0];playing=lambda:m(0x7d6)==0x79;menu=lambda:m(0x8f02)==0x7e and not playing()
def key(c,where=0x4573):
    ks=[v.bp(0x8043),v.bp(where)];end=time.time()+15;busy=0      # a game may start or end while waiting
    while 1:
        try: pc=v.go(max(.5,end-time.time()))
        except TimeoutError: v.cmd(0x85);[v.delbp(k) for k in ks];return False
        busy=busy+1 if m(0x30) else 0      # like the real keyboard: a key waits for the previous one, unless nobody reads it
        if (pc==0x8043)==playing() and not 0<busy<40: break
        v.cmd(0x71,b'\0\1\0')
    [v.delbp(k) for k in ks];v.poke(0x30,[c if isinstance(c,int) else ord(c)]);return True
def lines(): return open(LOG,errors='replace').read()
sent=[];typed=[]      # what has to reach the bridge
def dead(t):
    r=[]
    for _ in range(12): v.run(.05);r.append('%04x'%v.regs()['pc'])
    problem('keyboard dead',f"{t[:20]!r} activity {m(0x8f02):02x}/{m(0x8d):02x} 502e {m(0x502e):02x} 7d6 {m(0x7d6):02x} 423 {m(0x423):02x} 9fd {m(0x9fd):02x} e6ca {m(0xe6ca):02x} link {m(A['link'])} pcs {' '.join(r)}")
    if problems['keyboard dead']<3: v.dump(f"{D}_dead{problems['keyboard dead']}.vsf")
def type_in(t,enter=True,erase=False):
    slow=rnd.choice([.01,.03,.08]);letter=m(0x8f02)==0x16;odd=letter or menu() or m(A['link'])!=6;goal=re.sub(' +',' ',t[:119]).strip()
    for i,c in enumerate(t[:119]):
        if not key(c): return dead(t)
        if menu() or playing() or m(A['link'])!=6: odd=True      # with the bridge gone, the 1985 parser eats the words already typed
        v.run(slow)
        if erase and i<100 and rnd.random()<.1:      # near the limit the extra letter does not go in, and the key would delete a good one
            key('z');v.run(slow);key(8);v.run(slow)
    if enter:
        key('\r');v.run(.05)
        if goal and goal!='?': sent.append((time.time(),goal.lstrip('( '),odd or m(A['link'])!=6 and m(A['link'])!=1 or m(0x423)))
def arrived():
    "phrases sent and not seen by the bridge, in order"
    if m(0x8f02)==0x7e: sent[:]=[(time.time(),t,True) for _,t,_ in sent]      # there is no chat in the menu, card war or anagrams, and the bridge waits
    got=[re.sub(' +',' ',x.split('> ',1)[1]).strip() for x in lines().splitlines() if re.match(r'[\w ]{1,24}> ',x) and x.split('> ',1)[1][:1] not in '([' and not re.search(r'\[\w+, mood ',x)]
    for item in list(sent):
        when,t,odd=item
        if t in got[seen[0]:]: seen[0]+=got[seen[0]:].index(t)+1;sent.remove(item);counts['phrases']+=1
        elif time.time()-when>45:
            sent.remove(item)
            if odd: counts['not delivered, game or letter']+=1
            else: problem('phrase lost',f'{t!r} (activities since then {when_doing(when)}; still waiting {len(sent)}); last ones received: {got[-3:]}')
did=[]
def when_doing(t): return ' '.join(dict.fromkeys(a for w,a in did if w>=t-1))
seen=[0];counts=collections.Counter();stacks=collections.Counter()
STATIC=[(0xcbd9,0xcbff),(0xcc00,A['rhythm']-1),(A['count2']+1,0xcfff),(0x7f78,0x7ffd),(0x5bef,0x5bfd),(0x68b,0x755)]
def check():
    if br.poll() is not None: problem('bridge died',lines()[-300:]);return False
    if not playing():
        k=v.bp(0x9ff)
        try: v.go(20)
        except TimeoutError:
            v.cmd(0x85);v.delbp(k);r=v.regs();problem('main loop stopped',f"pc {r['pc']:04x} sp {r['sp']:02x} activity {m(0x8f02):02x}/{m(0x8d):02x}");v.dump(D+'.vsf');return False
        v.delbp(k);stacks[v.regs()['sp']]+=1
    for a,b in STATIC:
        x=v.mem(a,b);y=code[a]
        d=[a+i for i in range(len(x)) if x[i]!=y[i] and a+i not in known]
        if d: known.update(d);problem('memory changed',' '.join(f'{q:04x}:{y[q-a]:02x}>{x[q-a]:02x}' for q in d[:12]))
    if m(A['link']): linked[0]=time.time()
    elif time.time()-linked[0]>30: problem('not reconnecting',' '.join(f'{n} {m(A[n]):02x}' for n in('present','link','waiting','sending','action','pause','timeout','timeout2','thinking','ndots','msg'))+f" menu {m(0x8f02):02x}/{m(0x8d):02x} 7d6 {m(0x7d6):02x} 423 {m(0x423):02x} strip {v.mem(0x200,0x201).hex()} end {m(0x222):02x} seen {m(0xc00c):02x} ac4 {m(0xac4):02x} acia {v.mem(0xde00,0xde03).hex()} bridge log: {lines()[-60:]!r}");linked[0]=time.time()
    q=m(0x422)
    if ticks[1] is not None: ticks[0]+=(q-ticks[1])%12
    ticks[1]=q;x=lines()
    for l in x[errors[0]:].splitlines():
        if 'Traceback' in l or 'ERROR' in l or re.match(r'\w*(Error|Exception)\b',l): problem('bridge error',l[:200])
    errors[0]=len(x);arrived();return True
def wait(f,s):
    t=time.time()
    while time.time()-t<s:
        if f(): return True
        v.run(.08)
    return False
def obey(a):
    "asks for something and leaves the character alone: do they do what they said?"
    if menu() or playing() or m(0x8f02)==0x16 or not m(A['link']) or m(0x18f5)==0x4c or sent or time.time()-linked[1]<4: return      # just after a cut the C64 has not noticed yet
    n=len(lines());type_in(a.replace('_',' '))
    if not wait(lambda:re.search(r'\[\w+, mood ',lines()[n:]),20): return problem('no answer',a)
    done=re.search(r'\[(\w+), mood ',lines()[n:]).group(1)
    if done!=a: return          # already at it
    path=[]
    def there():
        x=m(0x8f02)
        if not path or path[-1]!=x: path.append(x)
        return x in DOES[a]
    k=wait(there,30);counts['obeyed' if k else 'not obeyed']+=1
    if not k: problem('said but not done',f'{a}; went through {bytes(path).hex(" ")}, now {m(0x8f02):02x}/{m(0x8d):02x}, food {m(0x3ef6)}, water {m(0x3551)}')
def clock():
    "minutes the C64 clock has moved, roughly (it is also changed on purpose)"
    return ticks[0]*5*60
ticks=[0,None]
def restart():
    global br
    # VICE itself (not the game) leaks something on every failed call, and after a dozen it can call no more: the emulator stands still until the new bridge listens
    v.cmd(0x81);br.kill();br.wait()
    sent.clear();old=lines().count('Bridge ready');br=start_bridge();t=time.time()
    while lines().count('Bridge ready')==old and time.time()-t<8: time.sleep(.05)
    linked[:]=[time.time()]*2
    seen[0]=sum(1 for x in lines().splitlines() if re.match(r'[\w ]{1,24}> ',x) and x.split('> ',1)[1][:1] not in '([' and not re.search(r'\[\w+, mood ',x))
def messenger():
    "another AI knocks at the same time (bridge/mcp.py); its messages must not disturb what is being typed"
    os.environ['SAVE']=T;import mcp;mcp.SAVE=T;n,a=rnd.choice([('house_status',{}),('tell_character',dict(message=rnd.choice(['play the piano','hello','put a record on','leave']))),('look_after',dict(what=rnd.choice(['food','water','record','ring_phone'])))])
    threading.Thread(target=lambda:mcp.handle(dict(method='tools/call',params=dict(name=n,arguments=a))),daemon=True).start()
MOVES=[(8,'messenger',messenger),(26,'chat',lambda:type_in(rnd.choice(CHAT),erase=rnd.random()<.2)),(24,'obey',lambda:obey(rnd.choice(list(DOES)))),(8,'interrupt',lambda:(type_in(rnd.choice(list(ACTIONS)).replace('_',' ')),v.run(rnd.random()),type_in(rnd.choice(CHAT)))),
 (5,'half a phrase',lambda:(type_in(rnd.choice(CHAT)[:20],enter=False),v.run(rnd.random()*3),key('\r'))),(5,'repeat',lambda:type_in('?')),(5,'just return',lambda:key('\r')),(8,'care',lambda:key(rnd.choice([6,23,4,18,2,16,3,1]))),
 (12,'silence',lambda:v.run(rnd.random()*6)),(2,'bridge restart',restart),(3,'phone rings',lambda:playing() or v.poke(0xe6c3,[0xff])),(2,'needs',lambda:playing() or (v.poke(0x416,[rnd.randrange(4)]),v.poke(0x419,[rnd.randrange(4)]))),
 (2,'time of day',lambda:playing() or v.poke(0x421,[rnd.choice([3,9,14,22,23])])),(6,'game keys',lambda:[key(rnd.choice([0x31,0x32,0x33,0x20])) for _ in range(3)] if menu() else playing() and [f(rnd.choice([1,3,5,5,1,7])) or v.run(.5) for _ in range(6)])]
def f(n):
    if not playing(): return
    k=v.bp(0x8043)
    try: v.go(6)
    except TimeoutError: v.cmd(0x85);v.delbp(k);return
    v.delbp(k);v.poke(0x32,[{1:0x20,3:0x28,5:0x30,7:0x18}[n]]);v.poke(0x8ec6,[0xff])
try:
    v.undump(R+'build/home.vsf');v.resource('Acia1Enable',1);inject(v);v.poke(0x334,bytes(12));v.poke(0x2cc,bytes(2));v.poke(0x2d3,bytes(8));v.poke(0xc00c,v.mem(0x222,0x222));code={a:v.mem(a,b) for a,b in STATIC};known=set();errors=[0];linked=[time.time(),0]
    if not wait(lambda:m(A['link']),15): problem('never connected')
    n=0
    while time.time()-t0<seconds:
        w,step,do=rnd.choices(MOVES,[x[0] for x in MOVES])[0];act=f'{step} @{m(0x8f02):02x}/{m(0x8d):02x}';history.append(act);did.append((time.time(),'%02x'%m(0x8f02)));os.environ.get('TRACE') and print(f'   {time.time()-t0:5.1f} {act} link {m(A["link"])} thinking {m(A["thinking"])} sending {m(A["sending"])} action {m(A["action"])} waiting {m(A["waiting"])} 7d6 {m(0x7d6):02x} strip {v.mem(0x200,0x201).hex()} ac4 {m(0xac4)} end {m(0x222):02x} seen {m(0xc00c):02x} waits {[x[1][:12] for x in sent]}',flush=True);n+=1;counts[step]+=1
        do();v.run(rnd.random()*.6)
        if not check(): break
    print(f'[{seed}] {n} moves in {time.time()-t0:.0f} s ({clock()/60:.0f} min of game); stack {dict(stacks)}; {dict(counts)}; PROBLEMS {dict(problems)}',flush=True)
finally: v.kill();br.kill()
sys.exit(1 if problems else 0)
