"""Private hourly journal only. The installed copy runs in JOURNAL_FORECASTS.
Only the verified read-only M1 interface and the frozen forecast calculator are used.
No trial DB, notifications, outcomes, broker writes or trade functions.
"""
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

D = Path(__file__).resolve().parent
BASE = D.parent
T = BASE/'Shadow_trial'
HOLD = BASE/'TRIAL_HOLD_20261221'
SITE = BASE.parent/'FX Research Journal'
DEST = SITE/'private'
SPOOL = D/'hours'
CONFIG = D/'journal_scope.json'
UTC = dt.timezone.utc
NY = ZoneInfo('America/New_York')
EAT = ZoneInfo('Africa/Nairobi')
PAIRS = ('EURUSD','USDCAD','XAUUSD')
REGISTRATION = '855e669927fbbbb3ef292ee31cb3a679b48211037db5d2bb1c1ed072260307bf'
MODEL = '473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087'
SEED = 'c4c453148ed2429589ea72c7783c51188ebaf699b6b910f6ec7409be8b37549b'
NOTICE = 'Independent research display only. Excluded from the held trial.'
ISSUE_LIMIT = 120

def require(v,reason):
    if not v:
        raise RuntimeError(reason)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def obj(p):
    return json.loads(p.read_text('utf8'))

def packed(x):
    return json.dumps(x,allow_nan=False,ensure_ascii=True,separators=(',',':'),sort_keys=True)

def stamp(t):
    return dt.datetime.fromtimestamp(t,UTC).isoformat(timespec='seconds')

def instant(s):
    return int(dt.datetime.fromisoformat(s).timestamp())

def safe_write(p,text,once=False):
    if p.is_symlink() or p.parent.resolve()!=p.parent:
        raise RuntimeError('Detached file')
    with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,encoding='utf-8',newline='\n',delete=False) as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    tmp=Path(f.name)
    try:
        if once:
            os.link(tmp,p)   # atomic and cannot replace an existing observation
        else:
            os.replace(tmp,p)
    finally:
        tmp.unlink(missing_ok=True)

def stopped():
    return any(p.exists() for p in (D/'STOP',HOLD/'STOP_JOURNAL',HOLD/'STOP',T/'run/STOP',
        T/'run/start.json',T/'run/complete.json'))

def guard():
    require(D.name=='JOURNAL_FORECASTS' and (SITE/'index.html').is_file(),'Install the reviewed local copy')
    require(DEST.is_dir() and DEST.resolve()==DEST and not stopped(),'Journal paused')
    reg=T/'registration.json'
    require(sha(reg)==REGISTRATION,'Registration changed')
    files=obj(reg)['files']
    for name in ('feed.py','model.py','storehouse.py','frozen/broker.json','frozen/broker_clock.py',
            'frozen/model_2024.json','frozen/schedule_2024.csv','frozen/thresholds.json',
            'frozen/hours.csv','frozen/calendar_2027.csv'):
        require(sha(T/name)==files[name],'Input digest mismatch')
    require(files['frozen/model_2024.json']==MODEL,'Unexpected model')
    return files

def schedule():
    with (T/'frozen/hours.csv').open(encoding='utf8') as f:
        rows=list(csv.DictReader(f))
    slots={}
    for r in rows:
        if r['schedule']=='scheduled':
            slots.setdefault(int(r['hour']),[]).append(r['symbol'])
    return slots,int(rows[-1]['hour'])

def file_for(t):
    return SPOOL/(dt.datetime.fromtimestamp(t,UTC).strftime('%Y%m%dT%HZ')+'.json')

def calculate(model,s,t,bars):
    lo=(t//86400-7)*86400
    past={k:v for k,v in bars.items() if lo<=k<t}
    require(model.reason(s,t)=='scheduled','Outside planned time')
    f=model.forecast(s,t,past)
    require(f['model_hash']==MODEL and f['instrument']==s and instant(f['source_minute_utc'])==t-60
            and instant(f['rv_end'])<=t and f['rv_count']==288 and f['benchmark'] is not None,
            'Unverified hourly input')
    return dict(symbol=s,start=stamp(t),end=stamp(t+21600),bid=f['bid'],score=f['probability'],
        cutoff=f['frozen_cutoff'],high=f['probability']>=f['frozen_cutoff'],benchmark=f['benchmark'],
        move=f['threshold_move'],vol=f['relative_volatility'],spread=f['spread'],events=f['events'],
        lastBar=f['source_minute_utc'],inputHash=f['input_hash'],priorDay=f['prior_complete_day'],
        firstReturn=f['first_return_start'],rvEnd=f['rv_end'])

def record(t,symbols,forecasts,at,mode,reason='No verified forecast by the deadline'):
    require(mode in ('replay','live','missed') and at>=t,'Invalid record time')
    if mode=='live' and at>=t+ISSUE_LIMIT:
        mode='missed'
        forecasts={}
    entries=[]
    for s in symbols:
        if s in forecasts and mode!='missed':
            entries.append(dict(forecasts[s],kind=mode,computed=stamp(at)))
        else:
            entries.append(dict(symbol=s,start=stamp(t),end=stamp(t+21600),kind='missed',
                    computed=stamp(at),reason=reason))
    return dict(scope=NOTICE,model=MODEL,registration=REGISTRATION,rows=entries)

def seed(model,slots):
    p=D/'initial_context.json.gz'
    require(sha(p)==SEED and not CONFIG.exists(),'Seed is missing, changed or already installed')
    with gzip.open(p,'rt',encoding='utf8') as f:
        src=json.load(f)
    last=src['through_anchor']
    require(stamp(last)=='2026-12-21T13:00:00+00:00','Wrong replay boundary')
    frames={s:{int(k):v for k,v in series.items()} for s,series in src['data'].items()}
    out=[]
    for t,syms in slots.items():
        if t>last:
            continue
        values={s:calculate(model,s,t,frames[s]) for s in syms}
        out.append(record(t,syms,values,int(time.time()),'replay'))
    require(sum(len(o['rows']) for o in out)==39,'Unexpected replay length')
    require(not stopped(),'Stop marker')
    if not (D/'replay.json').exists():
        safe_write(D/'replay.json',packed(out),once=True)
    require([[r['inputHash'] for r in b['rows']] for b in obj(D/'replay.json')]==
            [[r['inputHash'] for r in b['rows']] for b in out],'Conflicting replay')
    now=int(time.time())
    safe_write(CONFIG,packed(dict(created=stamp(now),firstLiveHour=stamp((now//3600+1)*3600),
       scope=NOTICE,model=MODEL,replay_sha256=sha(D/'replay.json'),reference_sha256=sha(D/'reference.json'),
       notifications=False,outcomes=False)),once=True)

def get_market(model,connect,anchor,wanted,now):
    quotes={}; proposals={}
    last=now//60*60-60
    with connect() as (auth,read):
        require(auth['investor'] and auth['demo'] and not auth['account_trading'] and not auth['algo_trading'],
                'Invalid read-only state')
        for s in PAIRS:
            if s not in wanted and not model.market(s,model.date(last)):
                continue
            first=(anchor//86400-7)*86400 if s in wanted else last-120
            # Only the previous minute and earlier may enter a forecast.
            bars=read(s,first,last)
            mark=bars.get(last)
            if mark and mark['valid']:
                quotes[s]={'bid':mark['close'],'asOf':stamp(last+60)}
            if s in wanted:
                try:
                    proposals[s]=calculate(model,s,anchor,bars)
                except RuntimeError as exc:
                    if str(exc) not in ('missing preceding minute','missing spread','missing prior complete day',
                                         'insufficient past volatility'):
                        raise
    return quotes,proposals

def project(rows):
    keep=('symbol','start','end','kind','computed','score','cutoff','high','benchmark',
          'bid','move','events','lastBar','spread','reason')
    return [{k:r[k] for k in keep if k in r} for r in rows]

def export(model,slots,last,config,state,quotes):
    require(not stopped(),'Journal paused')
    now=int(time.time())
    anchor=now//3600*3600
    rows=[r for item in obj(D/'replay.json') for r in item['rows']]
    # Include the complete scheduled history. Earlier files are never overwritten.
    first=instant(config['firstLiveHour'])
    for t in slots:
        if t<first or t>anchor:
            continue
        if file_for(t).is_file():
            batch=obj(file_for(t))
            require(batch['model']==MODEL and batch['registration']==REGISTRATION and
                batch['scope']==NOTICE and [r['symbol'] for r in batch['rows']]==slots.get(t) and
                all(instant(r['start'])==t for r in batch['rows']),'Invalid hourly entry')
            rows.extend(batch['rows'])
    rows.sort(key=lambda r:(-instant(r['start']),r['symbol']))
    upcoming={s:next((stamp(t) for t,g in slots.items() if t>anchor and s in g),None) for s in PAIRS}
    view=dict(schema=1,scope='research-display',time=stamp(now),state=state,firstLive=config['firstLiveHour'],
        model=MODEL,until=stamp(last),next=upcoming,current=slots.get(anchor,[]),quotes=quotes,
        rows=project(rows),reference=project(obj(D/'reference.json')),created=config['created'])
    safe_write(DEST/'forecast_view.js','window.FX_FORECAST_VIEW='+packed(view)+';\n')
    # Keep the downloadable issue register in sync, including missing slots.
    import io
    output=DEST/'hourly_issues.csv'
    last_file=max((instant(r['start']) for r in rows if r['kind']!='replay'),default=None)
    tag=D/'export_receipt.json'
    marker=[last_file,len(rows)]
    if not output.exists() or not tag.exists() or obj(tag)!=marker:
        stream=io.StringIO(newline='')
        cols=['symbol','kind','start','end','start_eat','end_eat','computed','score','cutoff','high','benchmark','bid','move','lastBar','reason','model']
        writer=csv.DictWriter(stream,fieldnames=cols,extrasaction='ignore')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r,model=MODEL,start_eat=dt.datetime.fromisoformat(r['start']).astimezone(EAT).isoformat(),
                end_eat=dt.datetime.fromisoformat(r['end']).astimezone(EAT).isoformat()))
        safe_write(output,'\ufeff'+stream.getvalue())
        safe_write(tag,packed(marker))

def tick(model,connect,slots,last):
    cfg=obj(CONFIG)
    require(not cfg['notifications'] and not cfg['outcomes'] and cfg['model']==MODEL and
      sha(D/'replay.json')==cfg['replay_sha256'] and sha(D/'reference.json')==cfg['reference_sha256'],'Scope mismatch')
    now=int(time.time());a=now//3600*3600
    start=instant(cfg['firstLiveHour'])
    state='outside schedule'
    for t,syms in slots.items():
        if start<=t<=a and t+ISSUE_LIMIT<=now and not file_for(t).exists():
            require(not stopped(),'Stop marker')
            safe_write(file_for(t),packed(record(t,syms,{},now,'missed')),once=True)
    due=slots.get(a,[]) if start<=a<=last and now<a+ISSUE_LIMIT and not file_for(a).exists() else []
    quotes={}
    if a>last:
        state='schedule expired'
    elif due or any(model.market(s,model.date(now//60*60-60)) for s in PAIRS):
        try:
            quotes,proposals=get_market(model,connect,a,due,now)
            state='verified' if quotes else 'no current bars'
            if due:
                at=int(time.time())
                if len(proposals)==len(due) or at>=a+60:
                    batch=record(a,due,proposals,at,'live')
                    require(not stopped(),'Stop marker')
                    safe_write(file_for(a),packed(batch),once=True)
                else:
                    state='waiting for inputs'
        except Exception as e:
            state='read unavailable'
            with (D/'health.jsonl').open('a',encoding='utf8') as f:
                f.write(packed({'time':stamp(int(time.time())),'error':type(e).__name__})+'\n')
    export(model,slots,last,cfg,state,quotes)
    return state

def main():
    if stopped():
        return
    guard()
    SPOOL.mkdir(exist_ok=True)
    require(SPOOL.resolve()==SPOOL,'Invalid journal storage')
    sys.path.insert(0,str(T))
    import model
    from feed import connect
    slots,last=schedule()
    if sys.argv[1:]==['--seed']:
        seed(model,slots)
    elif sys.argv[1:]!=['--tick']:
        raise ValueError('Select the local display mode')
    print(tick(model,connect,slots,last))

if __name__=='__main__':
    main()
