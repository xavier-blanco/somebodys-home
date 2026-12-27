"""A side door to the house: lets another program on this computer (bridge/mcp.py) pass messages to the character while the game is running.
One JSON object per line, on 127.0.0.1 only and with a key that only this user can read (save/door.json)."""
import asyncio,json,os,secrets,time
CARE=dict(food=(0xe6c4,255),dog_food=(0xe6c1,255),water=(0x30,0x17),record=(0x30,0x12),book=(0x30,0x02),pat=(0x30,0x10),ring_phone=(0xe6c3,255))     # what the CTRL keys do
MARK='[Message brought by {}] '
RULE="""
- Lines that begin with "[Message brought by ...]" were not typed on the C64: {player} sent them from outside, through another AI that acts as their messenger. Answer {player}, as always (or the messenger, if the message is clearly its own),
  and do what is asked, or not, just as if it had been typed. You may find it funny to have a butler running errands. Never write that mark yourself."""
class Message(str):
    "a phrase that did not come from the C64: whoever brought it is waiting for the answer"
    def __new__(c,text,answer): x=str.__new__(c,text);x.answer=answer;return x
class Door:
    def __init__(s,house): s.h=house;s.f=os.path.join(house.a.save,'door.json');s.key=secrets.token_urlsafe(24)
    async def open(s):
        s.server=await asyncio.start_server(s.visitor,'127.0.0.1',0,limit=65536)
        with open(os.open(s.f,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),'w') as g: json.dump(dict(port=s.server.sockets[0].getsockname()[1],key=s.key),g)
    async def visitor(s,rd,wr):
        try:
            q=json.loads(await asyncio.wait_for(rd.readline(),10))
            if not isinstance(q,dict) or not secrets.compare_digest(str(q.get('key','')).encode(),s.key.encode()): return
            try: r=await getattr(s,'do_'+str(q.get('do')))(q)
            except AttributeError: r=dict(error='unknown request')
            wr.write(json.dumps(r,ensure_ascii=False).encode()+b'\n');await wr.drain()
        except (ValueError,OSError,asyncio.TimeoutError,asyncio.IncompleteReadError): pass
        finally: wr.close()
    async def fresh(s):
        if not s.h.e or time.monotonic()-s.h.seen>3: await s.h.look()
    async def do_status(s,q):
        from bridge import describe
        h=s.h
        if not h.connected: return dict(connected=False)
        await s.fresh()
        if not h.e: return dict(connected=True,busy=True)
        return dict(connected=True,name=h.who[0] if h.who else '',player=h.who[1] if h.who else '',state=describe(h.e),up_to_date=time.monotonic()-h.seen<15,at_the_poker_table=h.at_table,
            on_the_phone=bool(h.phone_call and not h.phone_call.done()),player_inside_the_house=h.inside,last_words=h.said)
    async def do_tell(s,q):
        h=s.h;t=' '.join(str(q.get('message','')).split())[:400];by=''.join(c for c in str(q.get('by') or 'a messenger') if c.isalnum() or c in' .-')[:30]
        if not t: return dict(error='empty message')
        if not h.connected: return dict(connected=False)
        f=asyncio.get_running_loop().create_future();h.alone=0;h.last=time.monotonic();h.queue.put_nowait(Message(MARK.format(by)+t,f))
        try: return await asyncio.wait_for(f,100)
        except asyncio.TimeoutError: return dict(error='no answer yet: the character is busy')
    async def do_care(s,q):
        h=s.h;what=q.get('what')
        if what not in CARE: return dict(error='unknown')
        if not h.connected: return dict(connected=False)
        await s.fresh();e=h.e or {}
        if h.at_table or h.inside: return dict(error='not now: '+('they are playing poker' if h.at_table else 'the player is inside the house'))
        if what=='food' and e.get('activity')==0x2c: return dict(done=True,note='a delivery was already on its way')
        for _ in range(4 if what=='water' else 1):
            h.put(*CARE[what])
            if what=='water': await asyncio.sleep(.6)
        return dict(done=True)
