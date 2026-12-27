"""The player enters the house (src/visit.asm). It is a secret of the game: the character invites them, once there is trust."""
import asyncio,os,random,time
from datetime import datetime
C=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','compiled','')
def symbols(): return {l.split()[0]:int(l.split('$')[1],16) for l in open(C+'visit.sym') if '= $' in l}
DURATION=float(os.environ.get('VISIT_SECONDS','240'))
SEATED=(6,11)
PARSER=0xc04f     # while its table is overwritten, it takes whatever is typed as read and does nothing
MUTE=b'\x8e\x0c\xc0\x60'      # stx $c00c: rts
ORIGINAL=((0x18f5,b'\xa9\xfa\xcd'),(0x1697,b'\xbf\x14'),(0xaa3,b'\x20'))
VISIBLE={0:11,2:10}     # black and red get lost against the background
INVITATION='You have been turning it over for days and today you dare: invite this person to ENTER your house through the glass, something nobody has ever done. Say it like a secret, and ask them what colour their hair is and what shirt they are wearing, so you can recognise them on the other side. "action": "none", until they answer you.'
NOBODY="""
- If they ask to come into your house: nobody from outside has ever been in, and you do not know each other that well yet. Say so with an air of mystery and without explaining what it would take. "let_in" is not available."""
MAY_ENTER="""
- There is trust: {player} can ENTER your house through the glass ({times}). If they want to come in and you feel like it, "action" is "let_in", with the colour of their hair in "hair" and that of their shirt in "shirt"; if you do not know them, ask first, and if they would rather
  not say, choose them yourself. You sit down in your armchair and {player} appears standing by the fireplace. Nothing more than that happens: do not promise walks around the house or games inside."""
INSIDE="""
- RIGHT NOW {player} IS INSIDE your house, standing by the fireplace, one step from your armchair. It is extraordinary: talk to them as to someone right in front of you, not on the other side of the glass. The dog has hidden, because it does not trust outsiders.
  It is a good moment to ask them how everything looks from here, or to tell them something you would not say through the glass. They are the same size as you and cannot move from the spot.
  "action" can only be "none" or, if they want to go or it is time to part, "say_goodbye". If they ask you for something else, tell them it will have to wait until they are back on their side: you are not going to leave a guest alone."""
def trust(m):
    "three different days of chat and three things remembered about this person"
    return 'visit' in m or len(set(m.get('days',[]))|set(m['diary']))>=3 and len(m['memories'])>=3
def rules(c,player):
    if c.inside: return INSIDE.format(player=player)
    if not trust(c.m): return NOBODY
    v=c.m.get('visit',{}).get('dates',[])
    return MAY_ENTER.format(player=player,times=f'they have already been in {len(v)} '+('time' if len(v)==1 else 'times')+f', the last one on {v[-1]}' if v else 'they have never done it yet')

async def read(c,d):
    for _ in range(12):
        if not c.connected: raise ConnectionError
        try: return await c.read(d)
        except asyncio.TimeoutError: await asyncio.sleep(.3)     # the player was typing
    raise TimeoutError
async def drain(c):
    while c.out:
        if not c.connected: raise ConnectionError
        await asyncio.sleep(.1)
async def restore(c):
    "leaves the game as it was; also on reconnecting, if the link broke with someone inside"
    t=c.m.get('table')
    if not t: return
    t=bytes.fromhex(t)
    if (await read(c,0x18f5))[0]==0x4c or (await read(c,PARSER))[:4]==MUTE:      # otherwise it is a freshly loaded game
        for d,x in ORIGINAL: c.put(d,x)
        for i in range(4,len(t),16): c.put(0xc998+i-4,t[i:i+16])
        c.put(PARSER,t[:4]);await drain(c)
    c.m.pop('table',None);c.store()
async def enter(c,hair,shirt):
    "the whole length of the visit"
    sy=symbols();cod=bytearray(open(C+'visit.bin','rb').read());color=sy['color']-0xc998
    cod[color]=VISIBLE.get(shirt,shirt);cod[color+1]=VISIBLE.get(hair,hair);player=c.who[1]
    try:
        await drain(c)
        if c.m.get('table'): await restore(c)
        t=(await read(c,PARSER))[:4]
        for i in range(0,len(cod),32): t+=(await read(c,0xc998+i))
        c.m['table']=t[:4+len(cod)].hex();c.store()
        c.put(PARSER,MUTE)
        for i in range(0,len(cod),16): c.put(0xc998+i,bytes(cod[i:i+16]))
        end=time.monotonic()+120
        while 1:                                    # until they sit down
            await drain(c)
            if await c.look(1) and (c.e['activity'],(await read(c,0x8d))[0])==SEATED:
                c.put(0xaa3,0x2c);await drain(c)     # so they don't get up
                if await c.look(1) and (c.e['activity'],(await read(c,0x8d))[0])==SEATED: break
                c.put(0xaa3,0x20)
            if time.monotonic()>end: return await restore(c)
            await asyncio.sleep(.5)
        x=(await read(c,0x46c))[0]
        for d,v in((0x437,0xf),(0x442,8),(0x446,0),(0x46c,x|2),(0x1697,sy['still'].to_bytes(2,'little')),(0x18f5,b'\x4c'+sy['hook'].to_bytes(2,'little')),(sy['mode'],b'\1\0\1')): c.put(d,v)
        c.inside=True;c.leaving=False;c.alone=0;v=c.m.setdefault('visit',{}).setdefault('dates',[]);v.append(f'{datetime.now():%d %B %Y}');c.store()
        c.note(f'[{player} passes through the glass and ENTERS your house: they appear amid static by the fireplace. '+('It is the first time anyone from outside has come in' if len(v)==1 else f'That makes {len(v)} times now')+']')
        print('--- the player enters the house ---',flush=True)
        c.queue.put_nowait(f'({player} has just appeared beside you, amid static. React.)')
        t0=time.monotonic();gesture=t0+8;silences=0;parting=False
        while 1:
            await asyncio.sleep(.5)
            if not c.connected: raise ConnectionError
            now=time.monotonic();free=not c.busy and c.queue.empty() and not c.out
            if c.leaving and free: break
            if free and not parting and now-t0>DURATION and now-c.last>8:
                parting=c.leaving=True;c.queue.put_nowait(f'(The image of {player} is getting blurry: the signal is fading and they are about to return to their side of the glass. Say your farewells.)')
            elif free and now-c.last>45 and silences<2:
                silences+=1;c.last=now;c.queue.put_nowait('(A silence. The two of you are in the living room. Say something.)')
            elif free and now>gesture:              # looks at the screen for a moment and then back at the player
                gesture=now+random.uniform(7,15);c.put(sy['pose'],bytes([0x22,0,8,0]));c.put(sy['repaint'],1);await asyncio.sleep(2.5);c.put(sy['pose'],bytes([0x22,0x11,8,8]));c.put(sy['repaint'],1)
        c.put(sy['direction'],255)
        while (await read(c,sy['mode']))[0]: await asyncio.sleep(.3)
        c.inside=False;await restore(c);print('--- the player is back on their side ---',flush=True)
        c.note(f'[{player} dissolves into static and returns to their side of the glass. The dog reappears]')
        c.queue.put_nowait(f'({player} is now back on the other side of the glass and the dog has reappeared. Say just one sentence.)')
    except (ConnectionError,TimeoutError,asyncio.TimeoutError):
        if c.inside: c.note(f'[The signal suddenly cuts out and {player} disappears]')
        if c.connected: c.fixing=asyncio.create_task(restore(c))
    except Exception as e: print('ERROR in the visit:',e or type(e).__name__,flush=True)
    finally: c.inside=False;c.last=time.monotonic()
