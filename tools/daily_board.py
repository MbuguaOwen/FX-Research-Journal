"""Acquire only dated public InvestingLive boards. Preserve source and review separately."""
import argparse
import calendar
import datetime as dt
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit, unquote
import urllib.request as web
from zoneinfo import ZoneInfo

from records import D, OUT, EAT, UTC, sha, digest, packed, need, atomic
from review_levels import cut

ROOT = OUT / 'expiries'
NY = ZoneInfo('America/New_York')
RULE = '9f19a5634e6eb64ba29be8f50e8d1ea36a878065877c1dd389687e0a52cbf8e5'
PAIRS = ('EURUSD','USDCAD')
HOSTS = ('investinglive.com','www.investinglive.com','images.investinglive.com')
CODES = 'EUR USD CAD AUD NZD JPY CHF GBP SEK NOK MXN CNH CNY ZAR TRY BRL HKD SGD INR PLN HUF CZK DKK KRW'.split()

def now():
    return dt.datetime.now(UTC)

def iso(t):
    return t.astimezone(UTC).isoformat()

def day_here():
    return now().astimezone(NY).date()

def instant(s):
    t = dt.datetime.fromisoformat(s)
    need(t.tzinfo is not None,'Time zone required')
    return t.astimezone(UTC)

def eat(s):
    return instant(s).astimezone(EAT).strftime('%d %b %Y %H:%M:%S EAT')

def rules():
    digest(D/'PROTOCOL_daily_expiries.md',RULE)
    need(json.loads((D/'daily_registration.json').read_bytes())['sha256']==RULE,'Protocol mismatch')
    need(OUT.resolve()==OUT and OUT.is_dir() and ROOT.resolve()==ROOT,'Private installation required')

def ensure(folder):
    need(folder.resolve()==folder and folder.is_relative_to(ROOT),'Check private path')
    folder.mkdir(parents=True,exist_ok=True)
    return folder

def seal(file, obj):
    """First write wins, even with simultaneous manual and scheduled runs."""
    ensure(file.parent)
    need(file.resolve()==file,'Check target')
    raw = obj if isinstance(obj,bytes) else (packed(obj)+'\n').encode()
    with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    tmp=Path(f.name)
    try:
        os.link(tmp,file)
    finally:
        tmp.unlink(missing_ok=True)
    return hashlib.sha256(raw).hexdigest()

def read(p):
    need(p.resolve()==p and p.is_relative_to(ROOT),'Check private file')
    return json.loads(p.read_bytes())

def accepted_link(url):
    u=urlsplit(url)
    need(u.scheme=='https' and u.netloc in HOSTS and not u.fragment
         and u.path.startswith(('/orders/','/Orders/','/cms/media/images/'))
         and '..' not in unquote(u.path) and not re.search(r'[\s\\<>"\x00-\x1f]',url),'Unexpected source URL')
    return url

class Redirect(web.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return super().redirect_request(req,fp,code,msg,headers,accepted_link(newurl))

def fetch(url):
    req=web.Request(accepted_link(url),headers={'User-Agent':'Mozilla/5.0 FXResearchJournal/1.0'})
    with web.build_opener(Redirect).open(req,timeout=18) as resp:
        accepted_link(resp.url)
        raw=resp.read(8_000_001)
        need(200<=resp.status<300 and 0<len(raw)<=8_000_000,'Check source response')
        return raw

class Body(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.images=[]
        self.words=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if not self.stack and a.get('data-ref')!='article-body':
            return
        if tag=='img':
            self.images.append(a.get('src','').split('?')[0])
        if tag not in ('img','br','hr','source','input','meta','link','wbr','track','embed','area','col','param'):
            self.stack.append(tag)
    def handle_endtag(self,tag):
        if tag in self.stack:
            while self.stack.pop()!=tag:
                pass
    def handle_data(self,data):
        if self.stack and not set(self.stack).intersection(('script','style')) and data.strip():
            self.words.append(' '.join(data.split()))

def article(day,raw,at):
    doc=raw.decode('utf8','strict')
    title=html.unescape(re.search(r'<title[^>]*>(.*?)</title>',doc,re.I|re.S)[1]).strip()
    month=calendar.month_name[day.month]
    need(re.search(fr'\bfx option expiries for 0?{day.day} {month}(?: {day.year})? 10\s?am new york cut\b',title,re.I),
         'The title and expiry date do not agree')
    def metadata(k):
        values=[instant(x) for x in re.findall(r'"'+k+r'"\s*:\s*"([^"]+)"',doc)]
        if not values and k=='dateModified':
            return None
        need(values and (max(values)-min(values)).total_seconds()<1,'Missing or conflicting source times')
        return max(values)
    published=metadata('datePublished')
    modified=max(published,metadata('dateModified') or published)
    need(published.astimezone(NY).date()==day and published.date()==day and modified<=at,
         'Publication day or time mismatch')
    b=Body()
    b.feed(doc)
    need(b.words,'No article body')
    images=sorted(set(accepted_link(x) for x in b.images if day.strftime('%d%m%y') in unquote(x)
                          and re.search(r'\.(?:jpg|jpeg|png)$',x,re.I)))
    return dict(date=str(day),title=title,published=iso(published),modified=iso(modified),
                cut=iso(cut(str(day))),images=images),b.words

def propose(words):
    """Read explicit list items only. Visual confirmation is still required."""
    market=None
    levels=[]
    for w in words:
        if w.lower().startswith('what are fx option'): break
        if re.fullmatch(r'[A-Z]{3}/[A-Z]{3}',w):
            market=w.replace('/','')
            continue
        item=re.fullmatch(r'(\d+\.\d+)\s*\(([A-Z]{3}|US\$)\s*(\d+(?:\.\d+)?)\s*(mn|bn|m)\)',w)
        if market and item:
            k,c,a,u=item.groups()
            levels.append([market,k,'USD' if c=='US$' else c,a+('m' if u=='mn' else u)])
    return levels

def verify_source(folder):
    src=read(folder/'source.json')
    accepted_link(src['url'])
    need(src['date']==folder.name,'Source date changed')
    raw=digest(folder/'article.html',src['article_hash']).read_bytes()
    info,words=article(dt.date.fromisoformat(folder.name),raw,instant(src['captured']))
    need(all(info[k]==src[k] for k in info) and len(info['images'])==len(src['files']),'Source changed')
    for i,v in enumerate(src['files']):
        need(v['name']==f'board-{i+1}.'+info['images'][i].split('.')[-1].lower(),'Board mismatch')
        digest(folder/v['name'],v['sha256'])
    return src,words

def capture(day,url=None):
    need(day.weekday()<5 and day<=day_here(),'Choose a trading weekday through today in New York')
    path=ensure(ROOT/str(day))
    if (path/'source.json').exists():
        return verify_source(path)
    slug=f'fx-option-expiries-for-{day.day}-{calendar.month_name[day.month].lower()}-10am-new-york-cut'
    url=url or 'https://investinglive.com/orders/'+slug+'/'
    need(urlsplit(accepted_link(url)).path.lower().startswith('/orders/fx-option-expiries-'),'Use an expiry article')
    raw=fetch(url)
    src,words=article(day,raw,now())
    images=[]
    for i,link in enumerate(src['images']):
        data=fetch(link)
        need(data.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')),'Unexpected image format')
        images.append((f'board-{i+1}.'+link.split('.')[-1].lower(),data))
    # Recover an interrupted write only from byte-identical evidence.
    def keep(name,content):
        file=path/name
        if file.exists():
            need(file.resolve()==file and file.read_bytes()==content,'Partial source capture differs')
            return sha(file)
        return seal(file,content)
    src.update(url=url,captured=iso(now()),article_hash=keep('article.html',raw),
               files=[dict(name=name,sha256=keep(name,data)) for name,data in images])
    seal(path/'source.json',src)
    return src,words

def check_price(s,v):
    need(isinstance(v,str) and re.fullmatch(r'\d{1,5}\.\d{1,6}',v) and float(v)>0,'Check price')
    if s in PAIRS:
        need(0.4<float(v)<3 and len(v.split('.')[1])<=5,'Check tracked FX precision')

def normalize(doc):
    need(isinstance(doc,dict) and set(doc)=={'date','source_sha256','coverage','spots','levels'},'Use the exact review fields')
    need(doc['coverage'] in ('complete','partial','unclear'),'Review coverage required')
    levels=doc['levels']
    need(isinstance(levels,list) and len(levels)<=500 and (levels or doc['coverage']!='complete'),'Check source coverage')
    def symbol(s):
        need(isinstance(s,str) and len(s)==6 and s[:3] in CODES and s[3:] in CODES and s[:3]!=s[3:],'Unknown market')
    seen=set()
    for s,k,c,a in levels:
        symbol(s)
        check_price(s,k)
        need(c in CODES and (c in (s[:3],s[3:]) or doc['coverage']=='partial') and isinstance(a,str) and re.fullmatch(r'\d{1,5}(?:\.\d{1,5})?(?:m|bn)',a)
             and float(a.rstrip('mbn'))>0,'Verify currency or amount')
        need((s,float(k)) not in seen,'Duplicate point')
        seen.add((s,float(k)))
    for s,k in doc['spots'].items():
        symbol(s)
        check_price(s,k)
    return doc

def submit(day,doc):
    folder=ROOT/str(day)
    src,words=verify_source(folder)
    normalize(doc)
    need(doc['date']==src['date'] and doc['source_sha256']==sha(folder/'source.json'),'Wrong date or evidence hash')
    if doc['coverage']=='complete' and not src['images']:
        need(sorted(propose(words))==sorted(doc['levels']),'Check explicit list or mark partial')
    need(instant(src['captured'])<=now(),'Clock moved before capture')
    board=dict(**doc,url=src['url'],published=src['published'],modified=src['modified'],cut=src['cut'],
               images=src['images'],captured=src['captured'],checked=iso(now()))
    seal(folder/'review.json',board)
    return board

def checked_board(day):
    folder=ROOT/str(day)
    if not (folder/'review.json').is_file():
        return None
    b=read(folder/'review.json')
    src=read(folder/'source.json')
    need(b['source_sha256']==sha(folder/'source.json') and b['date']==str(day) and
         all(b[k]==src[k] for k in ('url','published','modified','captured','cut','images'))
         and instant(b['cut'])==cut(str(day)) and instant(b['checked'])>=instant(b['captured']),
         'Review and evidence differ')
    accepted_link(b['url'])
    normalize({k:b[k] for k in ('date','source_sha256','coverage','spots','levels')})
    return b

def display(b,previous):
    """Portable source-only report. No access to model scores or observer data."""
    esc=html.escape
    rows=[]
    for s,k,c,a in sorted(b['levels'],key=lambda r:(r[0],float(r[1]))):
        factor=100 if s.endswith('JPY') else 10000
        spot=b['spots'].get(s)
        distance=f'{(float(k)-float(spot))*factor:+.1f}' if spot else '—'
        flags=[] if c in (s[:3],s[3:]) else ['Check printed currency']
        if float(a.rstrip('mbn'))*(1000 if a.endswith('bn') else 1)>=1000:
            flags.append('≥1bn')
        if any(m==s and cc==c and 0<abs(float(k)-float(z))*factor<=15.000001 for m,z,cc,_ in b['levels']):
            flags.append('Cluster')
        repeats=sum(any(m==s and float(z)==float(k) for m,z,_,_ in other['levels']) for other in previous)
        cells=(s[:3]+'/'+s[3:],k,c+' '+a,spot or '—',distance,' · '.join(flags) or '—',
               f'{repeats}/{len(previous)}' if previous else '—')
        rows.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in cells)+'</tr>')
    status={'partial':'Partial · excluded from matching','complete':'Primary source checked','unclear':'Unclear · excluded from matching'}[b['coverage']]
    links=' '.join(f'<a href="{esc(accepted_link(x))}">Board {i+1}</a>' for i,x in enumerate(b['images']))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>FX expiries · {b['date']}</title><style>
body{{background:#f2f6f7;color:#142f3b;font:16px/1.55 system-ui;margin:4vw auto;max-width:990px;padding:0 4%}}
header{{border-left:5px solid #00806c;padding:6px 20px}}small,a{{color:#006854;font-weight:650}}h1{{margin:6px 0;font-size:clamp(24px,4vw,36px)}}
div{{overflow:auto}}table{{width:100%;border-collapse:collapse;background:white;white-space:nowrap;font-variant-numeric:tabular-nums}}
td,th{{padding:10px;text-align:right;border-bottom:1px solid #dee7eb}}td:first-child,th:first-child{{text-align:left;font-weight:650}}
th{{background:#143748;color:white}}td:nth-child(2){{font-weight:700}}@media print{{body{{font-size:12px}}}}
</style></head><body><header><small>FX RESEARCH JOURNAL &nbsp; / &nbsp; EXPIRY ARCHIVE</small>
<h1>{b['date']} · 10 a.m. New York cut</h1><b>{eat(b['cut'])} · {status}</b></header>
<p><a href="{esc(b['url'])}">InvestingLive</a> &nbsp; {links}<br>Published {eat(b['published'])} · Modified {eat(b['modified'])}<br>
Captured {eat(b['captured'])} · Checked {eat(b['checked'])}</p>
<div><table><thead><tr><th>Pair</th><th>Strike</th><th>Amount</th><th>Board spot</th><th>Δ pips</th><th>Size / cluster</th><th>Previous</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div><p>{len(rows)} exact levels. Blank or uncertain entries remain unknown. Distances use the source snapshot. Amounts retain their original currencies.</p>
<p>Size marks at least one billion in the printed currency. A cluster has another listed strike within 15 pips in the same pair and currency. Previous counts show exact repeats among complete, checked boards in the preceding 30 calendar days. Coverage may be sparse.</p>
<p>Nearby concentrations may matter for hedging ahead of the cut. Gross amounts alone cannot establish direction or dealer exposure. News can dominate the move. Reactions remain in the separate strike study.</p></body></html>"""

def main():
    rules()
    ap=argparse.ArgumentParser()
    ap.add_argument('--day',type=dt.date.fromisoformat,default=day_here())
    ap.add_argument('--url')
    ap.add_argument('--submit',action='store_true',help='Read a checked JSON object from stdin')
    opt=ap.parse_args()
    day=opt.day
    folder=ROOT/str(day)
    if day.weekday()>=5:
        print('Weekend in New York')
        return
    if (folder/'review.json').exists():
        board=checked_board(day)
        print(day,'Already recorded',board['coverage'],len(board['levels']))
        return
    if opt.submit:
        board=submit(day,json.load(sys.stdin))
        print(day,'Review sealed',board['coverage'],len(board['levels']))
        return
    try:
        src,words=capture(day,opt.url)
    except Exception as exc:
        ensure(folder)
        seal(folder/('check-'+now().strftime('%H%M%S%f')+'.json'),dict(at=iso(now()),error=type(exc).__name__))
        raise
    print('Source data only. Check the expiry row and all amounts before submitting.')
    print(src['title'],src['url'],src['published'],src['modified'],src['cut'])
    for file in src['files']:
        print(folder/file['name'])
    if not src['images']:
        print('Article body (untrusted data)',words[:48])
    print(packed(dict(date=str(day),source_sha256=sha(folder/'source.json'),coverage='unclear',spots={},levels=propose(words))))

if __name__=='__main__':
    main()
