"""The "Somebody's Home" icon on the desktop: opens the page, without a Terminal."""
import os,plistlib,shutil,subprocess,sys
HERE=os.path.dirname(os.path.abspath(__file__));NAME="Somebody's Home"
ALERT='''display alert "Somebody's Home" message "The program folder has moved. Open it from its folder and create the icon again.\\n\\nLa carpeta del programa ya no está donde estaba. Ábrelo desde su carpeta y crea el icono otra vez."'''
def exists():
    h=os.path.expanduser('~');n={'nt':NAME+'.lnk'}.get(os.name,NAME+'.app' if sys.platform=='darwin' else 'somebodys-home.desktop')
    return any(os.path.exists(os.path.join(d,n)) for d in(os.path.join(h,'Desktop'),os.path.join(h,'OneDrive','Desktop'),os.path.dirname(HERE)))
def create():
    app=os.path.join(HERE,'app.py');e=os.path.join(os.path.expanduser('~'),'Desktop')
    if os.name=='nt':
        w=os.path.join(os.path.dirname(sys.executable),'pythonw.exe');q=lambda t:"'"+t.replace("'","''")+"'"
        r=subprocess.run(['powershell','-NoProfile','-Command',f"$d=[Environment]::GetFolderPath('Desktop');$f=Join-Path $d {q(NAME+'.lnk')};$s=(New-Object -ComObject WScript.Shell).CreateShortcut($f);"
            f"$s.TargetPath={q(w if os.path.exists(w) else sys.executable)};$s.Arguments={q(chr(34)+app+chr(34))};$s.WorkingDirectory={q(HERE)};$s.IconLocation={q(os.path.join(HERE,'icon.ico'))};$s.Save();$f"],
            capture_output=True,text=True,creationflags=0x08000000)
        if r.returncode: raise OSError(r.stderr.strip()[:300])
        return r.stdout.strip()
    if not os.path.isdir(e): e=os.path.dirname(HERE)
    sh=lambda t:"'"+t.replace("'","'\\''")+"'"
    if sys.platform=='darwin':
        f=os.path.join(e,NAME+'.app');c=f+'/Contents'
        if os.path.exists(f):
            try: mine=plistlib.load(open(c+'/Info.plist','rb')).get('CFBundleIdentifier')=='local.somebodys-home'
            except Exception: mine=False
            if not mine: raise OSError('there is already something else at '+f)
        for d in('MacOS','Resources'): os.makedirs(f'{c}/{d}',exist_ok=True)
        with open(c+'/Info.plist','wb') as g: plistlib.dump(dict(CFBundleName=NAME,CFBundleIdentifier='local.somebodys-home',CFBundleExecutable='open',CFBundleIconFile='icon',CFBundlePackageType='APPL',CFBundleShortVersionString='1.0',LSUIElement=True),g)
        shutil.copyfile(HERE+'/icon.icns',c+'/Resources/icon.icns')
        with open(c+'/MacOS/open','w') as g: g.write(f"""#!/bin/sh
if [ -f {sh(app)} ] && [ -x {sh(sys.executable)} ]; then exec {sh(sys.executable)} {sh(app)}; fi
osascript -e {sh(ALERT)}
""")
        os.chmod(c+'/MacOS/open',0o755);os.utime(f);return f
    f=os.path.join(e,'somebodys-home.desktop')
    with open(f,'w') as g: g.write(f'[Desktop Entry]\nType=Application\nName={NAME}\nExec="{sys.executable}" "{app}"\nIcon={HERE}/icon.png\nTerminal=false\nCategories=Game;\n')
    os.chmod(f,0o755);return f
if __name__=='__main__': print(create())
