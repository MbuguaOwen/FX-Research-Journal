"""Record daily source availability and every qualifying FX expiry, outside the held trial."""
import argparse
import hashlib
import csv
import datetime as dt
import io
import json
import math
import subprocess
from pathlib import Path
import sys

import daily_board as source
from daily_board import ROOT, PAIRS, RULE, iso, instant, now, seal, checked_board
from records import D, M, OUT, F, R, MODEL, LIMITS, UTC, EAT, atomic, need, digest, packed, sha, read
import review_levels as hist

FIRST='2026-12-22'
EXAMPLE='2026-12-10'
HOUR=dt.timedelta(hours=1)
MODEL_RULE='597e5bb24326a4ceecf88a83d07c23902a44800e979f603654ba82556c8310f5'
MINUTES={'EURUSD':'a5e0c1f7780e45e0826d108d12f9d8b6f9bc6400d2407f8d4382dc6905ac0d3c',
         'USDCAD':'6b0a67c8a3d8e04c0f583bd7a3e2297941c54e2aa172f3b4d3869e3edc7b046b'}
REPLAY='b3b1bdbc9a3252281d2e7f77f840243176692b807240f6fb712ca55793e58c36'

def guard():
    source.rules()
    hist.guard()
    digest(D/'tools/review_levels.py','ddd7b8784fb238aa0caffbcf1bf29a9799fcd829c21aad15a1875f4889f02d95')
    digest(F/'forecast_feed.py',MODEL_RULE)
    need(not (ROOT/'STOP').exists(),'Expiry register is paused')
    sys.path.insert(0,str(F))
    import forecast_feed as feed
    feed.guard()
    scope=feed.obj(feed.CONFIG)
    need(scope['model']==MODEL and not scope['notifications'] and not scope['outcomes'],'Scope changed')
    return feed

def ticks(v):
    return round(float(v)*100000)

def decide(b,r,stamp,first,example=False):
    """No future prices are inputs to this function."""
    t=instant(r['start'])
    day=t.date().isoformat()
    symbol=r['symbol']
    cut=hist.cut(day)
    need(symbol in PAIRS and t.minute==t.second==t.microsecond==0 and t<cut<t+6*HOUR and stamp>=t,
         'Check window time or symbol')
    need(not example or (day==EXAMPLE and r['kind']=='replay'),'Replay boundary')
    w=dict(date=day,market=symbol,start=iso(t),end=iso(t+6*HOUR),cut=iso(cut),kind=r['kind'],
           computed=r.get('computed',''),recorded=iso(stamp),model=MODEL,protocol=RULE,
           cutoff=LIMITS[symbol],score=None,origin='Replay' if example else 'Late selection' if stamp>=cut else 'Forward',
           decision='',levels=[],bid=None,move_pips=None,from_utc='',source='',available='',first=False)
    def skip(msg):
        w['decision']=msg
        return w
    if r['kind']=='missed':
        need(r.get('score') is None,'Missed forecast with a score')
        return skip('Missed forecast')
    if not example and r['kind']!='live':
        return skip('Reconstructed')
    issued=t if example else instant(r['computed'])
    need(instant(r['lastBar'])==t-dt.timedelta(minutes=1) and instant(r['end'])==t+6*HOUR and
         t<=issued<=stamp and (issued-t).total_seconds()<120 and
         r['cutoff']==LIMITS[symbol] and 0<=r['score']<=1 and r['high']==(r['score']>=r['cutoff'])
         and 0<r['move']<1 and 0<r['bid']<3,'Unverified hourly issue')
    w['score']=r['score']
    if not r['high']:
        return skip('Below cutoff')
    if not b:
        return skip('No reviewed board at start')
    need(b['date']==day and instant(b['cut'])==cut and instant(b['published']).astimezone(source.NY).date()==t.date(),
         'Wrong expiry')
    w['source']=b['url']
    keys=('published','modified') if example else ('published','modified','captured','checked')
    available=max(instant(b[k]) for k in keys)
    w['available']=iso(available)
    if available>t:
        return skip('Board unavailable at start')
    if b['coverage']!='complete':
        return skip('Incomplete board')
    items=[(k,c,a) for s,k,c,a in b['levels'] if s==symbol]
    if not items:
        return skip('No listed point for pair')
    u=ticks(r['bid'])
    points=sorted(items,key=lambda a:(abs(ticks(a[0])-u),ticks(a[0])))
    ready=dt.datetime.fromtimestamp(math.ceil(issued.timestamp()/60)*60,UTC)
    w.update(first=first,bid=r['bid'],move_pips=round(10000*r['move'],4),from_utc=iso(ready),
             board_sha256=b['source_sha256'],decision='Matched')
    for idx,(k,c,a) in enumerate(points):
        price=ticks(k)
        delta=price-u
        near=abs(delta)<=r['move']*1e5+1e-7
        item=dict(level_id=day+'-'+symbol+'-'+str(price),strike=k,currency=c,amount=a,
                  pips=delta/10,near=near,role='Nearby' if near else 'Outside range',mirror='')
        if abs(delta)<=10:
            item['role']='Already in zone'
        elif first and idx==0 and near:
            mirror=2*u-price
            if any(abs(ticks(q[0])-mirror)<=20 for q in points):
                item['role']='Mirror overlaps'
            else:
                item.update(role='Nearest pair',mirror=f'{mirror/1e5:.5f}')
        w['levels'].append(item)
    return w

def evaluate(w,bars,reason=''):
    """bars contains closed UTC bid minutes in integer tenths of a pip."""
    u=ticks(w['bid'])
    a=int(instant(w['start']).timestamp())
    t=int(instant(w['from_utc']).timestamp())
    end=int(instant(w['cut']).timestamp())
    seq=[bars.get(i) for i in range(t,end,60)]
    missing=sum(not hist.check_bar(bar) for bar in seq)
    if not reason:
        if not hist.check_bar(bars.get(a-60)) or bars[a-60][3]!=u:
            reason='Start bid mismatch'
        elif missing or not seq:
            reason='Missing bid minutes'
    def follow(k):
        if reason:
            return dict(reaction='Censored',reason=reason)
        if abs(k-u)<=10:
            return dict(reaction='Already in zone')
        if t>a and (seq[0][0]-k)*(1 if u>k else -1)<=10:
            return dict(reaction='Censored',reason='At or past level on first full minute')
        result=hist.follow(k,u,seq,t)
        if result['reaction']=='Jumped over zone':
            return dict(reaction='Censored',reason='Jump over zone')
        return result
    results=[]
    for item in w['levels']:
        r=dict(**item,**follow(ticks(item['strike'])),paired=False)
        if item['mirror']:
            match=follow(ticks(item['mirror']))
            r['paired']=all(x['reaction'] not in ('Censored','Already in zone') for x in (r,match))
            r.update({'mirror_'+k:v for k,v in match.items()})
        results.append(r)
    return dict(missing=missing,expected=len(seq),levels=results)

def historical_windows():
    """One explicit illustration with already researched forecasts. No live writes."""
    table=digest(M/'all_hours.csv',REPLAY)
    for s,h in MINUTES.items():
        digest(R/'RETROSPECTIVE_REPLAY'/('MT5_'+s+'_minutes.csv'),h)
    anchor=hist.cut(EXAMPLE)
    for row in read(table):
        s=row['instrument']
        if row['feed']!='MT5' or s not in PAIRS or row['window_start_utc'][:10]!=EXAMPLE:
            continue
        t=instant(row['window_start_utc'])
        if not t<anchor<t+6*HOUR or row['schedule']!='scheduled' or row['status']!='scored':
            continue
        need(row['model_sha256']==MODEL,'Replay version')
        bid=float(hist.weekly(s,EXAMPLE)[int(t.timestamp())-60]['close'])
        yield dict(symbol=s,kind='replay',start=iso(t),end=iso(t+6*HOUR),cutoff=float(row['cutoff']),
                   score=float(row['probability']),high=row['would_alert']=='1',bid=bid,
                   move=1.5*bid*float(row['volatility']),lastBar=row['last_input_minute_utc'])

def prelaunch(boards,clock):
    """Make pre-launch misses and below-cutoff windows visible without scoring any paths."""
    from records import active
    all_rows=[]
    for r in read(digest(M/'all_hours.csv',REPLAY)):
        if r['feed']!='MT5' or r['instrument'] not in PAIRS or r['schedule']!='scheduled':
            continue
        day=r['window_start_utc'][:10]
        if day not in boards or not EXAMPLE<day<'2026-12-21':
            continue
        if not instant(r['window_start_utc'])<hist.cut(day)<instant(r['window_end_utc']):
            continue
        need(r['model_sha256']==MODEL and r['status']=='scored','Unexpected archive')
        all_rows.append(dict(symbol=r['instrument'],start=r['window_start_utc'],end=r['window_end_utc'],
            kind='replay',score=float(r['probability']),cutoff=float(r['cutoff']),lastBar=r['last_input_minute_utc']))
    all_rows.extend(r for r in active()[0]['rows'] if r['symbol'] in PAIRS and r['start'][:10]=='2026-12-21')
    for row in all_rows:
        t=instant(row['start'])
        day=t.date().isoformat()
        if not t<hist.cut(day)<t+6*HOUR:
            continue
        market=row['symbol']
        need(row['score']<row['cutoff']==LIMITS[market] and instant(row['lastBar'])==t-dt.timedelta(minutes=1),
             'Review pre-launch cohort')
        p=ROOT/day/'windows'/(market+t.strftime('-%H')+'.json')
        if not p.exists():
            seal(p,dict(date=day,market=market,start=iso(t),end=iso(t+6*HOUR),cut=iso(hist.cut(day)),
                  kind=row['kind'],computed=row.get('computed',''),recorded=iso(clock),model=MODEL,protocol=RULE,
                  cutoff=row['cutoff'],score=row['score'],origin='Pre-launch' if row['kind']=='live' else 'Replay',
                  decision='Below cutoff',levels=[],first=False,source=boards[day]['url'],
                  forecast_sha256=hashlib.sha256(packed(row).encode()).hexdigest()))

def issue_rows(feed,clock):
    slots,last=feed.schedule()
    need(clock.timestamp()<=last+3600,'Frozen schedule has ended')
    # The private writer owns all live or missed decisions. Never fill a missing slot.
    lower=int(instant(FIRST+'T00:00:00Z').timestamp())
    upper=clock.timestamp()
    for t,markets in sorted(slots.items()):
        if not lower<=t<=upper:
            continue
        start=dt.datetime.fromtimestamp(t,UTC)
        if not start<hist.cut(start.date().isoformat())<start+6*HOUR:
            continue
        path=feed.file_for(t)
        if not path.exists():
            continue
        batch=feed.obj(path)
        need(batch['model']==MODEL and batch['registration']==feed.REGISTRATION and
             batch['scope']==feed.NOTICE and [r['symbol'] for r in batch['rows']]==markets and
             all(instant(r['start'])==start and r['kind'] in ('missed','live') for r in batch['rows']),
             'Check immutable issue')
        for r in batch['rows']:
            if r['symbol'] in PAIRS:
                yield r

def lock_all(issues,clock,boards,example=False):
    first=set()
    for r in sorted(issues,key=lambda a:instant(a['start'])):
        t=instant(r['start'])
        day=t.date().isoformat()
        key=(day,r['symbol'])
        folder=source.ensure(ROOT/day/'windows')
        p=folder/(r['symbol']+t.strftime('-%H')+'.json')
        if not p.exists():
            b=boards.get(day)
            if b and key not in first:
                source.verify_source(ROOT/day)
            value=decide(b,r,clock,key not in first,example)
            value['forecast_sha256']=hashlib.sha256(packed(r).encode()).hexdigest()
            seal(p,value)
        w=source.read(p)
        need(w['protocol']==RULE and w['model']==MODEL and w['start']==iso(t) and
             w['forecast_sha256']==hashlib.sha256(packed(r).encode()).hexdigest(),'Review locked selection')
        if w['decision']=='Matched':
            need(w['first']==(key not in first),'Out-of-order issue')
            first.add(key)

def broker_minutes(feed,w):
    """Never launch MT5. Reuse the pinned, authenticated, read-only demo interface."""
    need(not feed.stopped(),'Journal paused')
    sys.path.insert(0,str(feed.T))
    from feed import connect
    start=int(instant(w['start']).timestamp())-60
    end=int(instant(w['cut']).timestamp())-60
    with connect() as (proof,read_bids):
        need(proof['investor'] and proof['demo'] and not proof['account_trading'] and
             not proof['algo_trading'],'Investor check')
        raw=read_bids(w['market'],start,end)
    return {k:[ticks(v[f]) for f in ('open','high','low','close')] for k,v in raw.items() if v['valid']}

def resolve(p,w,clock,feed,mode):
    final=p.parent.parent/'outcomes'/p.name
    if final.exists():
        result=source.read(final)
        need(result['selection']==sha(p) and result['protocol']==RULE,'Decision or outcome changed')
        return result
    end=instant(w['cut'])
    if not w['levels'] or clock<end+dt.timedelta(minutes=2) or mode=='export':
        return None
    reason=''
    raw={}
    if w['origin']=='Replay':
        if mode!='example':
            return None
        data=hist.load_day(w['market'],EXAMPLE,None)
        raw={k:v for k,v in data.items() if instant(w['start']).timestamp()-60<=k<end.timestamp()}
    elif mode=='tick':
        if clock>=end+4*HOUR:
            reason='Collection deadline passed'
        else:
            if clock.minute<2:
                return None
            try:
                raw=broker_minutes(feed,w)
            except (RuntimeError,ImportError,OSError,ValueError,KeyError,TimeoutError,subprocess.SubprocessError):
                return None
            if not raw:
                return None
    else:
        return None
    measurements=evaluate(w,raw,reason)
    result=dict(selection=sha(p),protocol=RULE,closed=iso(now()),observed_bars=raw,**measurements)
    seal(final,result)
    return result

WINDOW_COLS=('date market start end cut start_eat end_eat cut_eat kind origin computed recorded '
             'from_utc score cutoff bid move_pips decision first available source board_sha256 '
             'forecast_sha256 protocol model selection status closed expected missing').split()
LEVEL_COLS=('level_id strike currency amount pips near role touch touch_eat minutes reaction reason '
            'resolution_min followed mfe_pips mae_pips paired mirror mirror_touch mirror_reaction '
            'mirror_resolution_min mirror_reason mirror_mfe_pips mirror_mae_pips').split()

def csv_file(name,fields,items):
    dst=io.StringIO(newline='')
    writer=csv.DictWriter(dst,fieldnames=fields,extrasaction='ignore')
    writer.writeheader()
    writer.writerows(items)
    atomic(ROOT/name,'\ufeff'+dst.getvalue())

def outputs(clock,boards,feed,mode):
    selections=[]
    entries=[]
    for p in sorted(ROOT.glob('????-??-??/windows/*.json'),reverse=True):
        w=source.read(p)
        need(w['protocol']==RULE and w['model']==MODEL and w['market'] in PAIRS,'Unexpected selection')
        if w['levels']:
            need(w['board_sha256']==boards[w['date']]['source_sha256'],'Board changed')
        result=resolve(p,w,clock,feed,mode)
        status=w['decision']
        if result:
            status='Closed' if any(x['reaction']!='Censored' for x in result['levels']) else 'Censored'
            w.update({k:result[k] for k in ('expected','missing','closed')})
        elif w['levels']:
            status='Awaiting cut' if clock<instant(w['cut']) else 'Awaiting verified bars'
        level_rows=result['levels'] if result else w['levels']
        w.pop('levels')
        w.update(status=status,selection=sha(p))
        for k in ('start','end','cut'):
            w[k+'_eat']=instant(w[k]).astimezone(EAT).isoformat()
        selections.append(w)
        for x in level_rows:
            entries.append(dict(**w,**x,touch_eat=instant(x['touch']).astimezone(EAT).isoformat() if x.get('touch') else ''))
    selections.sort(key=lambda w:w['start'],reverse=True)
    entries.sort(key=lambda w:w['start'],reverse=True)
    by_day=[]
    checked=[]
    for day,b in sorted(boards.items()):
        folder=ROOT/day
        if b:
            stamp=dt.date.fromisoformat(day)
            before=[q for q in checked if q['coverage']=='complete' and (stamp-dt.date.fromisoformat(q['date'])).days<=30]
            report=folder/'report.html'
            if not report.exists():
                seal(report,source.display(b,before).encode('utf8'))
            checked.append(b)
            by_day.append(b)
        else:
            msg='Awaiting review' if (folder/'source.json').exists() else 'Awaiting source'
            if clock>=hist.cut(day):
                msg='No verified board by cut'
            by_day.append(dict(date=day,cut=iso(hist.cut(day)),coverage=msg,levels=[]))
    table=[]
    for b in checked:
        for s,k,c,a in b['levels']:
            table.append(dict(date=b['date'],market=s,strike=k,currency=c,amount=a,spot=b['spots'].get(s,''),
                              **{key:b[key] for key in ('coverage','published','modified','captured','checked','cut','url','source_sha256')}))
    csv_file('boards.csv','date market strike currency amount spot coverage published modified captured checked cut url source_sha256'.split(),table)
    csv_file('windows.csv',WINDOW_COLS,selections)
    csv_file('level_paths.csv',WINDOW_COLS+LEVEL_COLS,entries)
    receipt=ROOT/'worker.json'
    last=iso(clock) if mode=='tick' else source.read(receipt)['checked'] if receipt.exists() else None
    summary=dict(schema=1,protocol=RULE,scope='private-study',time=iso(clock),worker=last,boards=by_day[::-1],windows=selections,levels=entries)
    atomic(ROOT/'journal.js','window.FX_DAILY='+packed(summary)+';\n')
    return dict(boards=len(checked),rows=len(table),windows=len(selections),matched=sum(bool(w['decision']=='Matched') for w in selections),
                paths=len(entries),waiting=sum(w['status']=='Awaiting verified bars' for w in selections))

def run(mode):
    feed=guard()
    clock=now()
    source.ensure(ROOT)
    # Keep an explicit gap for any weekday the computer was offline.
    current=clock.astimezone(source.NY).date()
    d=dt.date.fromisoformat(FIRST)
    while d<=current:
        if d.weekday()<5:
            source.ensure(ROOT/str(d))
        d+=dt.timedelta(days=1)
    if mode=='tick' and current.weekday()<5 and str(current)>=FIRST:
        # Capture on a public, read-only connection. A later visual review is mandatory.
        folder=ROOT/str(current)
        attempts=sorted(folder.glob('check-*.json'))
        should_retry=not attempts or clock-instant(source.read(attempts[-1])['at'])>dt.timedelta(minutes=29)
        if (not (folder/'source.json').exists() and should_retry and clock.astimezone(EAT).hour>=9
                and clock<hist.cut(str(current)) and clock.minute>=2):
            try:
                source.capture(current)
            except Exception as err:
                seal(folder/('check-'+clock.strftime('%H%M%S%f')+'.json'),dict(at=iso(clock),error=type(err).__name__))
    boards={p.name:checked_board(p.name) for p in ROOT.glob('????-??-??') if p.is_dir()}
    if mode=='example':
        need(boards.get(EXAMPLE) and boards[EXAMPLE]['coverage']=='complete','Check the example board')
        lock_all(historical_windows(),clock,boards,True)
        prelaunch(boards,clock)
    if mode=='tick':
        lock_all(issue_rows(feed,clock),clock,boards)
    # All decisions are durable before any path is opened.
    receipt=outputs(clock,boards,feed,mode)
    stamp=iso(now())
    status=dict(checked=stamp,mode=mode,**receipt)
    atomic(ROOT/('worker.json' if mode=='tick' else 'last_export.json'),packed(status)+'\n')
    return status

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=('example','tick','export'))
    args=ap.parse_args()
    try:
        info=run(args.mode)
        if sys.stdout:
            print(packed(info))
    except Exception as err:
        if ROOT.resolve()==ROOT and ROOT.is_dir():
            with (ROOT/'errors.jsonl').open('a',encoding='utf8') as fp:
                fp.write(packed(dict(time=iso(now()),step=args.mode,error=type(err).__name__))+'\n')
        raise
