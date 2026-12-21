"""Build the portable 21 December report from local sources only.

Use --snapshot to also produce the private, point-in-time EUR/USD review.
The public HTML never embeds the forecast data. No network or broker calls.
"""
from pathlib import Path
import base64
import datetime as dt
import hashlib
import html
import json
import re
import sys

D = Path(__file__).resolve().parents[1]
PRIVATE = D / 'private'
NAME = 'expiry-2026-12-21'
MODEL = '473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087'

def read(name):
    return (D / name).read_text(encoding='utf-8')

def digest(s):
    return "'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"

def dated_rows(data, field, day):
    rows=[]
    retained=('start','end','computed','symbol','kind','cutoff','score','bid','move','lastBar','benchmark','high')
    for r in data[field]:
        t=dt.datetime.fromisoformat(r['start']).astimezone(dt.timezone.utc)
        if r['symbol']=='EURUSD' and t.date().isoformat()==day and 10<=t.hour<15:
            rows.append({k:r[k] for k in retained if k in r})
    if len({r['start'] for r in rows})!=len(rows) or len(rows)>5:
        raise ValueError('Duplicate window')
    return sorted(rows,key=lambda r:r['start'],reverse=True)

def private_review():
    raw=read('private/forecast_view.js').strip()
    prefix='window.FX_FORECAST_VIEW='
    if not raw.startswith(prefix) or not raw.endswith(';'):
        raise ValueError('Invalid private view')
    d=json.loads(raw[len(prefix):-1])
    if d['scope']!='research-display' or d['schema']!=1 or d['model']!=MODEL:
        raise ValueError('Unknown research scope')
    subset={k:d[k] for k in ['schema','scope','model','firstLive','time']}
    subset['rows']=dated_rows(d,'rows','2026-12-21')
    subset['reference']=dated_rows(d,'reference','2026-12-10')
    if not subset['rows'] or len(subset['reference'])!=5:
        raise ValueError('Missing historical rows')
    return subset

def fallback(js,packed):
    def td(fields):
        return '<tr>'+''.join('<td>'+html.escape(x)+'</td>' for x in fields)+'</tr>'
    board=js.split('const archive=')[0]
    rows=re.findall(r"\['([A-Z]{6})','([\d.]+)','([^']+)'\]",board)
    if len(rows)!=8:
        raise ValueError('Board count')
    parts=['<h2>21 December 2026 · New York cut at 18:00 EAT</h2>',
      '<p>Published at 08:59:46 EAT by <a href="https://investinglive.com/orders/fx-option-expiries-for-21-december-10am-new-york-cut/">InvestingLive</a>. EUR/GBP 0.8375 was 14 pips above the board spot. The largest reported amount was at USD/JPY 162.50.</p>',
      '<table><thead><tr><th>Pair</th><th>Strike</th><th>Amount</th></tr></thead><tbody>']
    parts.extend(td([s[:3]+'/'+s[3:],k,a]) for s,k,a in rows)
    parts.append('</tbody></table>')
    if packed:
        parts.append('<h3>Saved EUR/USD windows · UTC</h3><table><thead><tr><th>Start</th><th>Kind</th><th>Probability</th><th>Cutoff</th></tr></thead><tbody>')
        for r in packed['rows']:
            parts.append(td([r['start'],r['kind']]+[format(r[k],'.2%') if k in r else '—' for k in ['score','cutoff']]))
        parts.append('</tbody></table>')
    parts.append('<p>Open with JavaScript enabled for interactive details.</p>')
    return ''.join(parts)

def render(packed=None):
    style=read('journal.css')+'\n'+read('desk.css')
    board=read('expiry.js')
    program=board+'\n'
    if packed:
        payload=json.dumps(packed,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
        program+='window.FX_PACKED='+payload+';\n'
    program+=read('desk.js')
    if '</script' in program.lower() or '</style' in style.lower():
        raise ValueError('Unexpected markup')
    policy=digest(program)+('' if packed else " 'self' file:")
    kind='Private snapshot' if packed else 'FX Research Journal'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src {policy}; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>21 December 2026 · FX option expiries · {kind}</title>
<style>{style}</style>
</head>
<body data-report>
<main>
<header><div><small>{kind.upper()} &nbsp; / &nbsp; EXPLORATORY</small><h1>FX option expiries</h1></div></header>
<noscript>{fallback(board,packed)}</noscript>
<div class="page" id="expiries"></div>
<footer>East Africa Time · Exploratory only · Trial on hold · Trading and model notifications off</footer>
</main>
<script>{program}</script>
</body>
</html>
'''

def make(target,content):
    if target.is_symlink() or target.parent.resolve()!=target.parent:
        raise ValueError('Check output location')
    if '--check' in sys.argv:
        if target.read_text(encoding='utf8')!=content:
            raise ValueError('Report needs a rebuild')
    else:
        target.write_text(content,encoding='utf8',newline='\n')
    print(target.name,hashlib.sha256(content.encode()).hexdigest())

if __name__=='__main__':
    make(D/(NAME+'.html'),render())
    if '--snapshot' in sys.argv:
        make(PRIVATE/(NAME+'-snapshot.html'),render(private_review()))
