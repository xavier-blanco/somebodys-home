#!/usr/bin/env python3
"""Whatever was chosen in tools/install.py (settings.json) rules: in c64 mode it only starts the bridge, which calls the real C64; in emulator mode
   it launches the bridge and the game: fast, invisible loading, automatic date and time, and VICE at normal speed with the house already open.
   The house lives in save/ (disk and memory). Anything added after the command goes to VICE; BRAIN=echo to try it without AI;
   SAVE=folder and PORT=n to have another house; NAME=... to avoid typing it the first time."""
import json,os,shutil,socket,subprocess,sys,threading,time
from datetime import datetime
from lcp import VM as _VM,R
from vm import V
from build import build
SAVE=os.path.abspath(os.environ.get('SAVE',R+'save'))+'/';PORT=os.environ.get('PORT','6464')
SETTINGS=json.load(open(R+'settings.json',encoding='utf-8')) if os.path.exists(R+'settings.json') else {}
def ev(*a):
    "notices for the page (app/app.py)"
    if os.environ.get('LCP_APP'): print('@'+' '.join(a),flush=True)
def free_port():
    with socket.socket() as s: s.bind(('127.0.0.1',0));return s.getsockname()[1]
CHIP=['-drive8truedrive','-acia1','-acia1base','0xde00','-acia1irq','1','-acia1mode','1','-myaciadev','0','-rsdev1',f'127.0.0.1:{PORT}','-rsdev1baud','38400']
def bridge_cmd(*more):
    c=os.environ.get('BRAIN') or SETTINGS.get('ai')
    if not c:
        sys.path.insert(0,R+'bridge');import ai
        c=next(iter(ai.detect()),None)
        if not c: raise SystemExit('I cannot find any AI on this computer (Claude Code, Codex, Gemini CLI, Ollama or LM Studio).')
    return [sys.executable,'-u',R+'bridge/bridge.py','--brain',c,'--save',SAVE,*(['--model',SETTINGS['model']] if SETTINGS.get('model') else []),*(['--language',SETTINGS['language']] if SETTINGS.get('language') else []),*(['--news',SETTINGS['news']] if SETTINGS.get('news') else []),*(['--easy-care'] if SETTINGS.get('care')=='easy' else []),*more]
def table_language():
    from poker import guess_language
    try: chat=json.load(open(os.path.join(SAVE,'memory.json'),encoding='utf-8')).get('chat',[])
    except (OSError,ValueError): chat=[]
    return guess_language(chat,SETTINGS.get('language','en'))
def diary():
    "on closing the game; if interrupted, it will be written next time"
    ev('diary');print('Writing the diary... (a few seconds)',flush=True)
    try: subprocess.call(bridge_cmd('--diary'),timeout=90)
    except (KeyboardInterrupt,subprocess.TimeoutExpired): pass
def main():
    if SETTINGS.get('mode')=='c64':
        print('Load the disk on the C64. Leave this window open while you play; Ctrl+C to finish.',flush=True)
        br=subprocess.Popen(bridge_cmd('--call',SETTINGS['c64']))
        if os.environ.get('LCP_APP'): threading.Thread(target=lambda:(sys.stdin.readline(),br.terminate()),daemon=True).start()     # the page asks to finish
        try: br.wait()
        except KeyboardInterrupt: br.wait()
        return diary()
    os.makedirs(SAVE+'backups',exist_ok=True);house=SAVE+'house.d64';new=SAVE+'new.d64'
    build(house if os.path.exists(house) else R+'original/LCP0.D64',new,table_language())
    if not os.path.exists(house) or open(house,'rb').read()!=open(new,'rb').read():
        if os.path.exists(house): shutil.copy(house,SAVE+f'backups/house-{datetime.now():%Y%m%d-%H%M%S}.d64')
        shutil.copy(new,house)
    os.remove(new)
    snap=SAVE+'boot.vsf';prepare(house,snap)
    br=subprocess.Popen(bridge_cmd('--port',PORT));p=None
    try:
        time.sleep(1)
        if br.poll() is not None: ev('busy');raise SystemExit('The bridge does not start. Is another game already open?')
        # no monitors: with a window, VICE hangs if warp is switched off from outside
        p=subprocess.Popen([V,'-default',*CHIP,'-8',house,*sys.argv[1:],'-autostart',snap],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        ev('ready');print('Ready: click on the game and type to your character. When you finish, close VICE.',flush=True);restarts=0
        while p.poll() is None:
            if br.poll() is not None and restarts<5: restarts+=1;print('The bridge stopped; starting it again.',flush=True);br=subprocess.Popen(bridge_cmd('--port',PORT))      # soon: VICE gives up on the line after a dozen failed calls
            try: p.wait(2)
            except subprocess.TimeoutExpired: pass
    except KeyboardInterrupt: pass
    finally:
        br.terminate()
        if p and p.poll() is None: p.terminate()
        if p: br.wait();diary()
def prepare(house,snap):
    "fast loading in an invisible VICE; leaves a snapshot (with no disk inside) with the character at home"
    ev('preparing');print('Preparing the house...',flush=True);v=_VM([*CHIP,'-autostart',house],free_port())
    disk=lambda:open(house,'rb').read()
    try:
        new=False;n,f=v.bp(0xc1e7),v.bp(0xc2b5)
        if v.go(60)==0xc1e7:
            name=os.environ.get('NAME') or input('What is your name? (letters A-Z only) ')
            name=''.join(c for c in name.upper() if c==' ' or 'A'<=c<='Z').strip()[:20] or 'FRIEND'
            new=True;ev('moving');print('Your character is moving in: it takes about a minute...',flush=True);v.delbp(n);v.type_text(name+'\r');v.go(60)
        else: v.delbp(n)
        v.delbp(f);h=datetime.now();v.type_text(f'{h:%d%m%y%I%M}{"P" if h.hour>11 else "A"}');v.run(6);t=time.time()
        while v.mem(0x423,0x423)[0] or v.mem(0xc001,0xc002)!=b'\0\xcc' or v.mem(0x2a5,0x2a5)[0]&127:
            v.run(.3)
            if time.time()-t>240: raise SystemExit('Your character does not finish moving in. Try again.')
        before,t=disk(),time.time()
        while new and disk()==before and time.time()-t<20: v.run(.3)      # let it save the move
        while v.mem(0x2a5,0x2a5)[0]&127: v.run(.2)
        k=v.bp(0x0634);v.go(10);v.delbp(k)
        sym={l.split()[0]:int(l.split('$')[1],16) for l in open(R+'compiled/ai.sym') if '= $' in l}
        v.poke(sym['present'],bytes(12));v.poke(sym['mailbox'],bytes(5))          # so that it opens the line right from the start
        v.poke(sym['msg'],[sym['text2']-sym['texts']+1 if new else 0])  # just moved in: notice that they are ready
        v.cmd(0x41,bytes([1,0,len(snap.encode())])+snap.encode());v.quit()
    finally: v.kill()
if __name__=='__main__': main()
