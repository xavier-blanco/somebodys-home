#!/usr/bin/env python3
"""Gets the game ready. Asks for whatever is missing; if there is nobody to ask (an AI is running it), says what is missing and stops.
   install.py [--disk PATH.d64] [--ai claude|codex|gemini|ollama|lmstudio] [--model NAME] [--mode emulator|c64] [--c64 IP] [--icon] [--no-test]
   install.py --status     only looks at what is there and what is missing, without changing anything"""
import argparse,json,os,shutil,subprocess,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','bridge'))
import ai
from lcp import R
from vm import find_vice
from build import build
SETTINGS=R+'settings.json';DISK=R+'original/LCP0.D64';C64DISK=R+'c64-disk/lcp-ai.d64'
VICE='VICE (the emulator): on Mac and Windows, from https://vice-emu.sourceforge.io (on Mac, into the Applications folder); on Linux, the vice package and its ROMs. If it is somewhere else, set the VICE variable to the path of x64sc.'
def missing(what): raise SystemExit('MISSING: '+what)
def choose(what,ops,arg):
    if not sys.stdin.isatty(): missing(f'{what} Options: '+', '.join(f'{arg} {k}' for k in ops))
    print(what)
    for i,(k,t) in enumerate(ops.items(),1): print(f'  {i}. {t}')
    while 1:
        r=input('> ').strip()
        if r.isdigit() and 0<int(r)<=len(ops): return list(ops)[int(r)-1]
def type_in(what,arg):
    if not sys.stdin.isatty(): missing(f'{what} ({arg})')
    return input(what+' ').strip().strip('"\'').replace('\\ ',' ')
def make_icon():
    sys.path.insert(0,R+'app');import icon as i
    try: print('Icon created:',i.create())
    except OSError as e: print('Icon not created:',e)
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in('--disk','--model','--c64'): p.add_argument(x)
    p.add_argument('--ai',choices=ai.AIS);p.add_argument('--mode',choices=['emulator','c64'])
    for x in('--icon','--no-test','--status'): p.add_argument(x,action='store_true')
    a=p.parse_args();st=json.load(open(SETTINGS,encoding='utf-8')) if os.path.exists(SETTINGS) else {};found=ai.detect()
    if a.status:
        print('AIs found:',', '.join(f'{k} ({ai.NAMES[k]})' for k in found) or 'none');print('VICE:',find_vice() or 'not found')
        print('Game disk:','already here' if os.path.exists(DISK) else 'missing');print('Settings:',st or 'none yet');return
    if sys.version_info<(3,9): missing('Python 3.9 or later.')
    # the AI
    c=a.ai or st.get('ai')
    if c not in found:
        if a.ai: missing(f'{ai.NAMES[c]} is not installed or not running.')
        if not found: missing('an AI on this computer: Claude Code, Codex, Gemini CLI, Ollama or LM Studio (the last two, running and with a model).')
        c=found[0] if len(found)==1 else choose('Which AI will bring your character to life?',{k:ai.NAMES[k] for k in found},'--ai')
    if c!=st.get('ai'): st.pop('model',None)
    st['ai']=c
    if a.model: st['model']=a.model
    # the disk: the user's own is never modified
    if a.disk or not os.path.exists(DISK):
        d=os.path.expanduser(a.disk or type_in('Where is your game disk (.d64)? You can drag it here:','--disk PATH'))
        if not os.path.isfile(d): missing(f'{d} does not exist')
        if os.path.getsize(d) not in(174848,175531): raise SystemExit('That is not a .d64 image of a 1541 disk.')
        if not (os.path.exists(DISK) and os.path.samefile(d,DISK)):
            os.makedirs(R+'original',exist_ok=True);os.makedirs(R+'build',exist_ok=True)
            build(d,R+'build/lcp-ai.d64')            # this checks that it is the known edition
            if os.path.exists(DISK): os.chmod(DISK,0o644)
            shutil.copyfile(d,DISK)
    # where to play
    m=a.mode or st.get('mode') or choose('Where are you going to play?',dict(emulator='On this computer, with the VICE emulator',c64='On a C64 Ultimate, Ultimate 64 or Ultimate II+'),'--mode');st['mode']=m
    if m=='emulator' and not find_vice(): missing(VICE)
    if m=='c64':
        st['c64']=a.c64 or st.get('c64') or type_in('What is the IP address of the C64? (shown in the Ultimate menu)','--c64 IP')
        if os.path.exists(C64DISK): print('There was already a disk for the C64 and I am leaving it as it is:',C64DISK)
        else: os.makedirs(os.path.dirname(C64DISK),exist_ok=True);build(DISK,C64DISK,st.get('language','en'))
    if not a.no_test:
        print(f'Testing {ai.NAMES[c]}...',flush=True)
        try: t,s=ai.test(c,st.get('model'));print(f'  It answers: "{t}" ({s:.0f} s)')
        except Exception as e: raise SystemExit(f'{ai.NAMES[c]} does not answer: {e}\nAre you signed in? Open it once by hand and try again.')
    with open(SETTINGS,'w',encoding='utf-8') as f: json.dump(st,f,ensure_ascii=False,indent=1)
    if a.icon or (sys.stdin.isatty() and input('Put an icon on the desktop? (y/n) ').lower().startswith('y')): make_icon()
    print('\nREADY. To play:','open the icon' if a.icon else f'"{sys.executable}" "{R}app/app.py"')
    if m=='c64': print(f"""
In the Ultimate menu, just once (modem settings):
  - ACIA (6551) Mapping: DE00/NMI (address DE00)
  - Do RING sequence (incoming): Disabled
  - Listening Port: 3000
Copy {C64DISK} to the USB stick, mount the disk with writing allowed (the game saves your character's life there) and load it.""")
if __name__=='__main__': main()
