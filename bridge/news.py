"""Headlines of the day for the character to comment on. It only downloads a public list (RSS): nothing about the player is sent."""
import html,re,shutil,subprocess,sys,urllib.request
SOURCES=dict(es='https://feeds.bbci.co.uk/mundo/rss.xml',en='https://feeds.bbci.co.uk/news/world/rss.xml')
def download(url):
    "with curl if available: the python.org Python for Mac comes without certificates"
    if shutil.which('curl'):
        p=subprocess.run(['curl','-sfL','--proto','=http,https','-m','8','--max-filesize','3000000','-A','Mozilla/5.0 (RSS reader)','--url',url],stdout=subprocess.PIPE)
        if p.returncode: raise RuntimeError(f'cannot download them (curl {p.returncode})')
        return p.stdout
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (RSS reader)'}),timeout=8) as f: return f.read(3_000_000)
def headlines(url=SOURCES['en'],n=8):
    x=download(url).decode('utf-8','replace')
    ts=[]
    for i in re.findall(r'<(?:item|entry)\b.*?</(?:item|entry)>',x,re.S):
        t=re.search(r'<title[^>]*>(.*?)</title>',i,re.S)
        if not t: continue
        t=re.sub(r'<!\[CDATA\[(.*?)\]\]>',r'\1',t[1],flags=re.S);t=' '.join(re.sub(r'<[^>]+>','',html.unescape(t)).split())[:160]
        if t and t not in ts: ts.append(t)
    return ts[:n]
if __name__=='__main__': print('\n'.join(headlines(*sys.argv[1:2])))
