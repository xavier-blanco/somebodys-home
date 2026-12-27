"""The poker table: uploads to the C64 the in-game chat (src/table.asm) and the texts in the player's language, looks at the cards and comments.
   Addresses in the 1985 Poker file: $ea message on screen, $8ec9 the character's chips, $8ecb the player's and $8ecd the pot (in BCD), $8edd who wins,
   $8eec the cards (even, the player's; odd, the character's), $8d1d countdown until the character gets up."""
import asyncio,os,random,re,sys,time
C=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','compiled','')
BUTTONS=['ANTE','BET','PASS/CLR','DISCARD','DRAW','STAY','SEE','RAISE','CALL','FOLD','QUIT','','ENTER']
TEXTS={'es':(['JUGAR','APOSTAR','PASAR','CAMBIAR','CAMBIAR','SERVIDO','VER','SUBIR','IGUALAR','ME VOY','SALIR','','ACEPTAR'],
 ['¿Jugamos?','¿Hay suerte?','Veo tu apuesta.','Por mí, bien.',' ','¿Cambias? (1-5)','¿Apuestas?','Paso.','Paso.','Lo veo.','¡Subo 10!','¡Empate!','¡Qué suerte!','¡Gano yo!','Vale.','Uf, no voy.','¿Qué haces?','Pido 1.','Pido 2.','Pido 3.','¿Voy de farol?','¡Me has pelado!','¡Te he dejado seco!','Me retiro.','Pido 4.','¡Subo 20!']),
 'en':(BUTTONS,['Ante up!','Feel lucky?',"I'll see it.",'Suits me.',' ','Swap any? (1-5)','Want to bet?','I pass.','I pass.',"I call.",'Raise 10!',"It's a tie!","Lucky you!",'I win!!!','Ok.','I fold.','Your move?','I take 1.','I take 2.','I take 3.','Is it a bluff?','You cleaned me!',"You're broke!","I'm out.",'I take 4.','Raise 20!'])}
GREETING={'es':'F1 juega y F7 te levanta cuando quieras. Para hablarme, escribe y RETURN.','en':'F1 plays, F7 leaves any time. To talk to me, just type and press RETURN.'}
SUITS=['hearts','diamonds','spades','clubs'];FACE={11:'J',12:'Q',13:'K',14:'ace'}
def card(c): return f'{FACE.get((c&15)+1,(c&15)+1)} of {SUITS[c>>4&3]}'
def hand(m):
    v=sorted(((c&15)+1 for c in m),reverse=True);n=sorted(((v.count(x),x) for x in set(v)),reverse=True);f=lambda x:str(FACE.get(x,x))
    flush=len({c>>4&3 for c in m})==1;straight=len(n)==5 and (v[0]-v[4]==4 or v==[14,5,4,3,2])
    k=[a for a,_ in n]
    if flush and straight: return 'a straight flush'
    if k[0]==4: return f'four {f(n[0][1])}s'
    if k==[3,2]: return f'a full house, {f(n[0][1])}s over {f(n[1][1])}s'
    if flush: return 'a flush'
    if straight: return 'a straight'
    if k[0]==3: return f'three {f(n[0][1])}s'
    if k[:2]==[2,2]: return f'two pair, {f(n[0][1])}s and {f(n[1][1])}s'
    return f'a pair of {f(n[0][1])}s' if k[0]==2 else 'nothing, high card '+f(v[0])
COMMENT="""

RIGHT NOW you are playing poker with {player} at your kitchen table, with your usual cards and play-money chips. Comment on what has just happened at the table, in the language {player} used in your last
conversation (if there has been none, in {language}), whatever the language of these instructions: ONE sentence of 70 characters at most, in character and with a card player's banter. Do not explain the rules or repeat the chip counts.
Reply only with the "text" field."""
SCHEMA={"type":"object","properties":{"text":{"type":"string"}},"required":["text"],"additionalProperties":False}
HINTS={'es':set('que de la el en y a los las un una por con no si es lo te me se tu mi como muy bien hola pon ponte quien donde cuando estas tienes eres juega vamos algo para esta'.split()),
 'en':set('the you is are what how do and to of in my your it that hello hi play put on who where when can have i am was lets something some with for this'.split())}
def guess_language(chat,default='en'):
    "the one the player types in, even if the page is in another"
    p=' '.join(x[1] for x in chat[-40:] if x[0]=='user' and x[1][:1]!='(').lower().replace('?',' ').replace(',',' ').split();n={k:sum(w in v for w in p) for k,v in HINTS.items()}
    return default if abs(n['es']-n['en'])<2 else max(n,key=n.get)
def texts(lang):
    "[(address, bytes)] of buttons and messages, the latter packed together with their pointers; build.py leaves them already in place on the disk"
    from bridge import to_c64
    but,msgs=TEXTS[lang];r=[(0x8919+9*i,b.ljust(8).encode()+b'\xff') for i,b in enumerate(but)]
    d=0x89e0;ptr=b'';data=b'';seen={}
    for m in msgs:
        if m not in seen: seen[m]=d+len(data);data+=to_c64(m).encode('ascii')+b'\xff'
        ptr+=seen[m].to_bytes(2,'little')
    assert d+len(data)<=symbols()['sit'],(lang,d+len(data)-symbols()['sit'])
    return r+[(0x89a8,ptr),(d,data)]
def patches(lang):
    "what changes in the Poker file on the disk: texts, keyboard reader (asleep until the bridge arrives) and F7 = get up, also in the middle of a hand"
    sy=symbols()
    return texts(lang)+[(sy['sit'],code('sit','end2')),(0x8004,sy['sit'].to_bytes(2,'little'))]+[(a,b'\n') for a in(0x8bdb,0x8bdf,0x8be3,0x8bef,0x8bf3)]
BREAK=dict(es=dict(drink='Un momento, que me muero de sed. Bebo algo y seguimos.',eat='Un momento, que me muero de hambre. Como algo y seguimos.'),en=dict(drink='Hold on, I\'m parched. I\'ll have a drink and we\'ll go on.',eat='Hold on, I\'m starving. I\'ll have a bite and we\'ll go on.'))
class Table:
    def __init__(s,house,wrap): s.c=house;s.wrap=wrap;s.ready=False;s.hands=0;s.v=None;s.talk=None;s.ending=None;s.away=False
    async def put(s,where,data):
        "in small chunks: the game stops while each one arrives"
        for i in range(0,len(data),16): s.c.put(where+i,data[i:i+16])
        while s.c.table_out and s.c.at_table: await asyncio.sleep(.05)
    async def set_up(s,label):
        sy=symbols();s.i=guess_language(s.c.m['chat'],s.c.a.language);await s.put(0x8d1e,b'\x20')             # so they don't get bored meanwhile: at first they only wait 20 s
        if label!=texts(s.i)[0][1]:
            for d,x in texts(s.i): await s.put(d,x)     # disk made in another language: takes a few seconds more
        await s.put(0x8d1f,code('emit','end1'))
        for d,x in((0x86b5,b'\x08'),(0x86c3,b'\0'),(0x86c7,b'\x6a'),(0x86cb,b'\x27')): await s.put(d,x)      # the messages, to line 8, the only one that gets erased
        await s.put(0x8044,sy['key'].to_bytes(2,'little'))
        s.c.table_out+=b'\x0c';s.ready=True
    async def look(s):
        a=await s.c.read(0x8ec9);b=await s.c.read(0x8ee9);z=await s.c.read(0xea);n=lambda i:int(a[i:i+2].hex()) if a[i:i+2].hex().isdigit() else 0
        s.v=dict(me=n(0),you=n(2),pot=n(4),wins=a[0x14],msg=z[0],cards=list(b[3:13]));return s.v
    def own(s): return [c for c in s.v['cards'][1::2] if c&15] if s.v else []
    def situation(s):
        "for the chat: what the character knows (they don't see the player's cards until the end)"
        if not s.v: return 'playing poker, at the kitchen table'
        v=s.v;m=s.own();over=v['msg'] in(0,0xb,0xc,0xd,0xf,0x17)
        return ('playing poker with this person, at the kitchen table. '+f"Chips: you {v['me']}, this person {v['you']}, in the pot {v['pot']}. "
          +('You are between hands. ' if over or len(m)<5 else f"Your cards, which they cannot see: {', '.join(map(card,m))} ({hand(m)}). Don't seriously tell them what you hold, but you may bluff or mislead; you don't know theirs. ")
          +'Answer in 75 characters at most. Here you can do nothing but play: "action" is "none", or "leave_game" only if this person wants to stop; if they ask you for something else, that action, and you will both get up to do it')
    def say(s,text):
        r=s.wrap(text) or ['']
        s.c.table_out.append(5)
        for i in range(0,len(r),2): s.c.table_out+=b'\x0c'+'\r'.join(r[i:i+2]).encode('ascii')+b'\0'*5
    def thinking(s): s.c.table_out+=b' .\0.\0.'
    def leave(s): s.c.table_out+=b'\0\0';s.c.put(0x8d1d,b'\1\1')
    async def run(s):
        try:
            t=bytes(await s.c.read(0x8919))[:9]
            if t not in [texts(i)[0][1] for i in TEXTS]: return   # another game: leave it alone
            await s.set_up(t);print('--- poker ---',flush=True);s.say(GREETING[s.i]);before=None
            while s.c.at_table:
                await asyncio.sleep(.7)
                if s.c.table_out: continue
                try: v=await s.look()
                except asyncio.TimeoutError: continue          # the player is typing
                try: doing=(await s.c.read(0x8f02))[0]
                except asyncio.TimeoutError: continue
                away=doing in(0x1d,0x4a,0x3c,0x2b,0x20)           # as in 1985: thirst or hunger pause the game, and then they come back to the table
                if away and not s.away: s.say(BREAK.get(s.i,BREAK['en'])['drink' if doing==0x1d else 'eat'])
                s.away=away
                if away: continue
                if v['msg'] in(0xc,0xd,0xf,0x17) and v['pot'] and v['msg']!=before: continue      # the pot is still being paid out
                if v['msg']!=before:
                    e=s.event(v,before);before=v['msg']
                    if e and not s.c.busy and s.c.queue.empty() and not (s.talk and not s.talk.done()): s.talk=asyncio.create_task(s.comment(e))
        except asyncio.TimeoutError: pass
        except Exception as e: print('ERROR at the poker table:',e or type(e).__name__,file=sys.stderr,flush=True)
    def event(s,v,before):
        m=v['msg'];mine,yours=[[c for c in v['cards'][i::2] if c&15] for i in(1,0)]
        if m in(0xb,0xc,0xd):
            s.hands+=1;shown=f'You had {hand(mine)}; {s.c.who[1]}, {hand(yours)}.' if len(mine)==len(yours)==5 else ''
            q={0xb:'A tie: the pot stays for the next hand.',0xc:f'{s.c.who[1]} won the hand.',0xd:'You won the hand.'}[m]
        elif m in(0xf,0x17): s.hands+=1;shown='';q=f'You folded: the pot goes to {s.c.who[1]}.'
        elif m==0 and before not in(None,0,4,0xb,0xc,0xd,0xf,0x17): s.hands+=1;shown=f'You had {hand(mine)}.' if len(mine)==5 else '';q=f'{s.c.who[1]} folded and you take the pot.'
        elif m in(0x15,0x16): s.ending=f'{s.c.who[1]} cleaned you out: you ran out of chips.' if m==0x15 else f'You left {s.c.who[1]} without any chips.';return
        else: return
        return f'{q} {shown} Chips: you {v["me"]}, {s.c.who[1]} {v["you"]}.'
    async def comment(s,e):
        print('   [table: '+e+']',flush=True);t0=time.time()
        try: t=await s.line(e)
        except Exception as x: return print('AI ERROR at poker:',x or type(x).__name__,file=sys.stderr,flush=True)
        if not s.c.at_table or s.c.busy: return
        print(f'{s.c.who[0]}> {t}   [{time.time()-t0:.1f} s]',flush=True);s.say(t);s.c.m['chat'].append(['assistant',t]);s.c.note(f'[Playing poker] {e} YOU: {t}');s.c.store()
    async def line(s,e): return await s.c.say_line(COMMENT,f'(Poker: {e})',SCHEMA)
    def finish(s):
        "they have got up: returns what happened, or nothing if they never got to play"
        s.ready=False
        if s.talk: s.talk.cancel()
        if s.hands and s.v: return f'Hands played: {s.hands}. '+(s.ending or f"Chips at the end: you {s.v['me']}, {s.c.who[1]} {s.v['you']} (you both started with 200).")
def code(a,b):
    sy=symbols()                                             # table.bin starts at the lower gap, "sit"
    with open(C+'table.bin','rb') as f: return f.read()[sy[a]-sy['sit']:sy[b]-sy['sit']]
def symbols():
    r={}
    with open(C+'table.sym') as f:
        for l in f:
            n,x=[y.strip() for y in l.split('=')]
            if x[0]=='$' or x.isdigit(): r[n]=int(x[1:],16) if x[0]=='$' else int(x)
    return r
