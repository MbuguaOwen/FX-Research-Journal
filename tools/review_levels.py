"""Independent, local-only research. No broker access. Selections must precede paths."""
import csv, datetime as dt, hashlib, json, math, re, sys
from pathlib import Path
from zoneinfo import ZoneInfo
from collections import Counter,defaultdict
from functools import lru_cache

D=Path(__file__).resolve().parents[1]
P=D.parent
W=D/'private/study'
R=P/'Expansion Review and Shadow'
M=R/'RETROSPECTIVE_REPLAY/MONTHLY_SIGNALS_2026_11'
L=P/'EURUSD Expiry Lab'
FX=P/'Project 02/FX_OPTIONS_RESEARCH/06_PRICE_DATA_PHASE/Dukascopy_M1_Bid'
UTC=dt.timezone.utc
NY=ZoneInfo('America/New_York')
PAIR=('EURUSD','USDCAD')
PROTOCOL='a02de567a0e907dd0100cd194cf7833365f3b6803ea72afcd2b6633a3c62afeb'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def guard():
    x=json.loads((D/'expiry_registration.json').read_text())
    if x['sha256']!=PROTOCOL or sha(D/x['file'])!=PROTOCOL:raise ValueError('Study definition changed')
def checked(p,s):
    if sha(p)!=s.lower():raise ValueError('Source mismatch '+p.name)
    return p
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as fp:yield from csv.DictReader(fp)
def write(p,records):
    with p.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(records[0]))
        w.writeheader();w.writerows(records)
def when(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00'))
def cut(day):return dt.datetime.fromisoformat(day).replace(hour=10,tzinfo=NY).astimezone(UTC)
def stored(p):return json.loads(p.read_bytes())
def now():return dt.datetime.now(UTC).isoformat()
def csv_price(s):return FX/s/(s+'_M1_BID_20161001_20261116.csv')
@lru_cache(6)
def weekly(s,day):
    start=dt.date.fromisoformat(day)
    monday=start-dt.timedelta(days=start.weekday())
    filename=M/'inputs'/f'MT5_{s}_{monday}.json'
    if not filename.exists(): filename=R/'RETROSPECTIVE_REPLAY'/f'MT5_{s}_minutes.csv'
    if filename.suffix=='.csv':
        return {int(when(r['utc']).timestamp()):r for r in rows(filename) if r['valid']=='1'}
    return {int(k):r for k,r in stored(filename)['bars'].items() if r['valid']}
def candidates():
    starts=defaultdict(list)
    s25=checked(R/'Review_v2/replay_2025.csv','6a77e6142777990e5676f3a04e828f15e417244fe3e43ecbcb341c4b7542ff16')
    vals={(r['instrument'],r['anchor_utc']):(float(r['start_bid']),1.5*float(r['vol_6h'])) for r in rows(checked(R/'windows.csv','1b856572f63f805169c537a04cd4d1dbdb895e71f4c0112137b132167ef9e81a'))}
    for r in rows(s25):
        s,t=r['instrument'],when(r['anchor_utc'])
        if s not in PAIR or float(r['fixed'])<float(r['threshold']):continue
        day=t.isoformat()[:10]
        if t<cut(day)<t+dt.timedelta(hours=6):
            b,x=vals[s,r['anchor_utc']]
            starts[day,s].append((t,b,x,float(r['fixed'])))
    for r in rows(checked(M/'all_hours.csv','b3b1bdbc9a3252281d2e7f77f840243176692b807240f6fb712ca55793e58c36')):
        s,t=r['instrument'],when(r['window_start_utc']);day=t.isoformat()[:10]
        if s not in PAIR or r['feed']!='MT5' or r['schedule']!='scheduled' or r['status']!='scored':continue
        if float(r['probability'])<float(r['cutoff']) or not t<cut(day)<t+dt.timedelta(hours=6):continue
        if when(r['last_input_minute_utc'])!=t-dt.timedelta(minutes=1):raise ValueError('Bad input time')
        b=float(weekly(s,day)[int(t.timestamp())-60]['close'])
        starts[day,s].append((t,b,1.5*float(r['volatility'])*b,float(r['probability'])))
    return starts
def source_index(starts):
    images={r['report_id']:r for r in rows(checked(L/'inputs/Image_Asset_Register.csv','e1a71ca332f883580cc914d36fbd82c185968e098f406e67e4908d71435157f6')) if r['download_status']=='downloaded'}
    days=sorted({d for d,s in starts})
    base={r['expiry_date']:r for r in rows(checked(L/'inputs/Daily_Reports.csv','08c931af7178ebe3f141cee1da2f911a2593b0b3b4370e132b31f8ddf6431ecc')) if r['source_id']=='S01' and r['publication_date']==r['expiry_date'] and r['expiry_date'] in days}
    out=[]
    for day in days:
        link=pub=mod=asset=ah=note=''
        forward=L/'forward/boards/source'/day
        if (forward/'evidence.json').exists():
            e=stored(forward/'evidence.json')
            link,pub,mod=e['source_url'],e['published_utc'],e['modified_utc']
            f=checked(forward/'article.html',e['article_hash'])
            if e['images']:f=checked(forward/e['images'][0]['file'],e['images'][0]['sha256'])
        elif day in base:
            e=base[day];link,pub=e['source_url'],e['publication_time_utc']
            f=checked(P/'Project 02'/e['original_capture_path'],e['capture_sha256'])
            if e['report_id'] in images:
                im=images[e['report_id']]
                f=checked(P/'Project 02'/im['local_path'],im['sha256'])
        else:note='Missing same-day board'
        if not note:
            asset=str(f.relative_to(P));ah=sha(f)
            if pub[:10]!=day or 'investinglive.com/' not in link.lower():note='Unverified publication'
        out.append(dict(date=day,pairs=' '.join(s for s in PAIR if (day,s) in starts),published=pub,modified=mod,source=link,asset=asset,sha256=ah,reason=note))
    return out
def inventory():
    guard();W.mkdir(exist_ok=True)
    starts=candidates();meta=source_index(starts)
    write(W/'sources.csv',meta)
    print(len(starts),'pair dates;',len(meta),'distinct dates;',Counter(Path(r['asset']).suffix for r in meta))

def selection():
    guard()
    if (W/'selection_lock.json').exists():raise FileExistsError('Already selected')
    starts=candidates()
    meta={r['date']:r for r in rows(W/'sources.csv')}
    reviewed={(r['date'],r['instrument']):r for r in rows(W/'board_review.csv')}
    out=[]
    for (day,s),hours in sorted(starts.items()):
        z=meta[day]
        r=reviewed.get((day,s))
        if z['asset']:checked(P/z['asset'],z['sha256'])
        ready=max([when(z[k]) for k in ('published','modified') if z[k]],default=None)
        usable=sorted((t,b,x,score) for t,b,x,score in hours if ready and t>=ready)
        note=z['reason']
        if not note and not usable:note='No timely board'
        if not note and not r:raise ValueError(day+' missing review')
        if not note and not r['points']:note=r['review']
        final=cut(day).isoformat()
        item=dict(date=day,symbol=s,feed='Dukascopy' if day[:4]=='2025' else 'MT5',cut=final,
            starts=len(hours),start='',score='',published=z['published'],modified=z['modified'],bid='',move_pips='',
            review=r['review'] if r else '',points=r['points'] if r else '',near='',strike='',distance_pips='',mirror='',status='',source=z['source'])
        if usable:
            t,b,x,p=usable[0]
            u=round(1e5*b)
            item.update(start=t.isoformat(),score=p,bid=round(b,5),move_pips=round(x*1e4,4))
            if not note:
                points=sorted({round(float(v)*1e5) for v in r['points'].split()},key=lambda k:(abs(k-u),k))
                near=[k for k in points if abs(k-u)<=x*1e5+1e-7]
                item['near']=' '.join(f'{q/1e5:.4f}' for q in near)
                if not near:note='Outside expansion distance'
                else:
                    k=near[0];mirror=2*u-k
                    item.update(strike=k/1e5,distance_pips=(k-u)/10,mirror=mirror/1e5)
                    if abs(k-u)<=10:note='Already in zone'
                    elif any(abs(mirror-v)<=20 for v in points):note='Mirror overlaps listed zone'
        item['status']=note or 'Selected'
        out.append(item)
    if len(out)!=136 or len(meta)!=96:raise ValueError('Universe changed')
    write(W/'selection.csv',out)
    lock=dict(utc=now(),protocol=PROTOCOL,files={p:sha(W/p) for p in ['sources.csv','board_review.csv','selection.csv']},
              scope='Exploratory. Selected without scoring price paths.')
    with (W/'selection_lock.json').open('x') as fp:json.dump(lock,fp,indent=2)
    print(lock)
    for s in PAIR:print(s,Counter(r['status'] for r in out if r['symbol']==s))

def load_day(s,day,m):
    if day[:4]=='2026':
        return {k:[round(1e5*float(v[key])) for key in ['open','high','low','close']] for k,v in weekly(s,day).items() if v['valid']}
    out={}
    i=m.find((day+'T').encode())
    if i<0:return out
    m.seek(i)
    while (line:=m.readline()) and line[:10].decode()==day:
        t,*q=line.decode().strip().split(',')
        k=int(when(t).timestamp())
        if k in out:raise ValueError('Duplicate minute')
        out[k]=[round(float(v)*1e5) for v in q[:4]]
    return out
def check_bar(b):
    return b is not None and 0<b[2]<=min(b[0],b[3])<=max(b[0],b[3])<=b[1]
def follow(k,b,seq,t):
    side=1 if b>k else -1
    out=dict(touch='',minutes='',reaction='Untouched',resolution_min='',followed='',mfe_pips='',mae_pips='')
    def distances(v):
        return ((v[1]-k,k-v[2]) if side>0 else (k-v[2],v[1]-k))
    for j,v in enumerate(seq):
        fav,adv=distances(v)
        if fav < -10:
            out['reaction']='Jumped over zone'
            return out
        if adv < -10:continue
        stamp=dt.datetime.fromtimestamp(t+60*j,UTC).isoformat()
        after=list(map(distances,seq[j+1:j+31]))
        out.update(touch=stamp,minutes=j,followed=len(after),
                   mfe_pips=max(0,max((x[0] for x in after),default=0))/10 if after else '',
                   mae_pips=max(0,max((x[1] for x in after),default=0))/10 if after else '')
        if max(fav,adv)>=50:
            out.update(reaction='Ambiguous',resolution_min=0)
        else:
            out['reaction']='Unresolved' if len(after)==30 else 'Short follow-up'
            for elapsed,(upper,lower) in enumerate(after,1):
                if max(upper,lower)<50:continue
                out.update(reaction='Ambiguous' if min(upper,lower)>=50 else 'Bounce' if upper>=50 else 'Through',resolution_min=elapsed)
                break
        break
    return out
def wilson(k,n):
    if not n:return None
    p=k/n;z=1.95996398454;mid=p+z*z/(2*n);half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(max(0,(mid-half)/(1+z*z/n)),6),round(min(1,(mid+half)/(1+z*z/n)),6)]
def stats(l):
    n=len(l)
    a=sum(bool(r['strike_touch']) for r in l);b=sum(bool(r['mirror_touch']) for r in l)
    both=sum(bool(r['strike_touch'] and r['mirror_touch']) for r in l)
    return dict(n=n,dates=len(set(r['date'] for r in l)),strike=a,mirror=b,both=both,onlyStrike=a-both,onlyMirror=b-both,neither=n-(a+b-both),
        strikeCI=wilson(a,n),mirrorCI=wilson(b,n),gapPP=round(100*(a-b)/n,2) if n else None,
        reactions={k:dict(Counter(r[k+'_reaction'] for r in l if r[k+'_touch'])) for k in ['strike','mirror']})
def locked():
    guard()
    lock=stored(W/'selection_lock.json')
    if lock['protocol']!=PROTOCOL or lock['files']['selection.csv']!='622d0de60b6876a988113a3c2d83b412c42463dcd906d66e8cd6da78fd319920':
        raise ValueError('Unexpected selection')
    for p,v in lock['files'].items():checked(W/p,v)
    return lock
def score():
    import mmap
    lock=locked()
    history=list(rows(W/'selection.csv'))
    samples=[]; extra=[]
    for s in PAIR:
        with csv_price(s).open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
            for r in history:
                if r['symbol']!=s or r['status']!='Selected':continue
                t=int(when(r['start']).timestamp());end=int(when(r['cut']).timestamp());b=round(1e5*float(r['bid']))
                marks=load_day(s,r['date'],m)
                if not check_bar(marks.get(t-60)) or marks[t-60][3]!=b:raise ValueError('Start bid mismatch '+r['date'])
                seq=[marks.get(k) for k in range(t,end,60)]
                missing=sum(not check_bar(v) for v in seq)
                out={**r,'minutes_expected':len(seq),'missing':missing,'path':'Scored'}
                for role in ('strike','mirror'):
                    value=round(1e5*float(r[role]))
                    result=follow(value,b,seq,t) if not missing else {k:'' for k in follow(0,1,[],0)}
                    out.update({role+'_'+key:v for key,v in result.items()})
                    if result['reaction']=='Jumped over zone':out['path']='Gap over zone'
                if missing:out['path']='Incomplete path'
                samples.append(out)
                if out['path']=='Scored':
                    for price in r['near'].split():
                        k=round(1e5*float(price))
                        extra.append(dict(date=r['date'],symbol=s,start=r['start'],cut=r['cut'],bid=r['bid'],level=k/1e5,offset_pips=(k-b)/10,
                            selected=(k==round(float(r['strike'])*1e5)),**follow(k,b,seq,t)))
    usable=[q for q in samples if q['path']=='Scored']
    summary={s:dict(audit=dict(Counter(r['status'] for r in history if r['symbol']==s)),
        paths=dict(Counter(r['path'] for r in samples if r['symbol']==s)),
        overall=stats([q for q in usable if q['symbol']==s]),
        byYear={yr:stats([q for q in usable if q['symbol']==s and q['date'].startswith(yr)]) for yr in ('2025','2026')}) for s in PAIR}
    write(W/'paired_paths.csv',samples);write(W/'nearby_levels.csv',extra)
    payload=dict(protocol=PROTOCOL,selection=lock['files']['selection.csv'],scope='Exploratory research only',dates=len({r['date'] for r in usable}),records=len(history),summary=summary,details=samples,nearby=extra)
    (W/'summary.json').write_text(json.dumps(payload,ensure_ascii=True,indent=2),encoding='utf8')
    print('Complete pair dates',len(usable),'distinct dates',payload['dates'],'near levels',len(extra))
    for s,b in summary.items():print(s,b['paths'],b['overall'])
    return payload
if __name__=='__main__':
    if sys.argv[1:]==['--score']:score()
    elif sys.argv[1:]==['--select']:selection()
    elif sys.argv[1:]==['--sources'] and not (W/'selection_lock.json').exists():inventory()
    else:print('Local study is locked. --score recomputes paths using only the registered selection.')
