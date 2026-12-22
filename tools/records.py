"""Build a local history from pinned score files. No outcome calculations or broker calls."""
import csv, datetime as dt, hashlib, json, io, os, tempfile, sys
from pathlib import Path
from collections import Counter
from zoneinfo import ZoneInfo
import review_levels as levels

D=Path(__file__).resolve().parents[1]
OUT=D/'private'
R=D.parent/'Expansion Review and Shadow'
M=R/'RETROSPECTIVE_REPLAY/MONTHLY_SIGNALS_2026_11'
V=R/'Review_v2'
F=R/'JOURNAL_FORECASTS'
UTC=dt.timezone.utc
EAT=ZoneInfo('Africa/Nairobi')
MODEL='473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087'
LIMITS={'EURUSD':0.59737045915335,'USDCAD':0.652816576808851,'XAUUSD':0.5757000593169241}
HEADER=['market','feed','group','start_utc','probability','cutoff','hour_rate','schedule','state','recorded_utc']
def need(val,why):
    if not val:raise RuntimeError(why)
def sha(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(name,expect):
    need(sha(name)==expect,'Archive changed '+name.name)
    return name
def read(name):
    with name.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
def packed(o):
    return json.dumps(o,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
def atomic(name,text):
    need(name.parent.resolve()==name.parent and not name.is_symlink(),'Check destination')
    with tempfile.NamedTemporaryFile('w',delete=False,dir=name.parent,newline='',encoding='utf8') as f:
        f.write(text)
    tmp=Path(f.name)
    try:os.replace(tmp,name)
    finally:tmp.unlink(missing_ok=True)
def utc(s):return dt.datetime.fromisoformat(s).astimezone(UTC)
def stamp(s):return utc(s).isoformat(timespec='seconds')
def num(x):return None if x in ('',None) else float(x)
def crosses(row):return row[4] is not None and row[5] is not None and row[4]>=row[5]
def archive():
    answers=[]
    def add(s,feed,group,start,p,limit,rate,sch,status,alert):
        r=[s,feed,group,stamp(start),num(p),num(limit),num(rate),sch,status,'']
        need(r[5]==LIMITS.get(s),'Cutoff changed')
        if r[4] is not None:
            need(0<=r[4]<=1 and (alert is None or crosses(r)==bool(int(alert))),'Invalid crossing')
        else:need(status!='scored','Missing forecast')
        answers.append(r)
    a=digest(V/'scores_2024.csv','f0458d56f6d45a0bc4d4f1632ecbf41030a2010aac4634f64cd3e5a7055aa0fc')
    b=digest(V/'replay_2025.csv','6a77e6142777990e5676f3a04e828f15e417244fe3e43ecbcb341c4b7542ff16')
    c=digest(D.parent/'Range Expansion Lab/forecasts.csv','7780420dda4955eaaed9aa15562cbd1dee1b7e8840a46401bd519f8574a93453')
    d=digest(M/'all_hours.csv','b3b1bdbc9a3252281d2e7f77f840243176692b807240f6fb712ca55793e58c36')
    digest(V/'model_2024.json',MODEL)
    for r in read(a):
        s=r['instrument'];add(s,'Dukascopy','Training',r['anchor_utc'],r['probability'],LIMITS[s],None,'training','scored',r['at_or_above'])
    for r in read(b):add(r['instrument'],'Dukascopy','2025 replay',r['anchor_utc'],r['fixed'],r['threshold'],r['schedule'],'eligible','scored',r['fired'])
    core={(r[0],r[3]):r[4] for r in answers if r[2]=='2025 replay'}
    for r in read(c):
        key=(r['instrument'],stamp(r['anchor_utc']))
        if key[0] in LIMITS:
            need(abs(core[key]-float(r['fixed']))<1e-10,'2025 replay disagreement')
        else:
            need(key[0] in ('USDJPY','AUDUSD'),'Unexpected study market')
            add(key[0],'Dukascopy','Other study',key[1],r['fixed'],None,None,'eligible','scored',None)
    recent={}
    for r in read(d):
        need(r['model_sha256']==MODEL,'Unexpected replay version')
        add(r['instrument'],r['feed'],'2026 replay',r['window_start_utc'],r['probability'],r['cutoff'],r['hour_reference'],r['schedule'],r['status'],r['would_alert'])
        recent[(r['instrument'],r['feed'],stamp(r['window_start_utc']))]=num(r['probability'])
    old=digest(R/'RETROSPECTIVE_REPLAY/hourly_replay.csv','05089e8128b2cd88f7d6aa8e7823abbe740a08d9d0bcb306a721fb73a269d728')
    n=0
    for r in read(old):
        score=recent[r['instrument'],r['feed'],stamp(r['anchor_utc'])]
        previous=num(r['probability'])
        need(previous==score or (previous is not None and score is not None and abs(previous-score)<1e-10),'Nested replay discrepancy')
        n+=1
    need(n==720 and len(answers)==37583 and sum(crosses(r) for r in answers if r[2]=='2025 replay')==759,'Archive totals')
    need(len(set((r[0],r[1],r[3]) for r in answers))==len(answers),'Duplicate feed hour')
    answers.sort(key=lambda r:r[3],reverse=True)
    return answers
def active():
    raw=(OUT/'forecast_view.js').read_text(encoding='utf-8').strip()
    prefix='window.FX_FORECAST_VIEW='
    need(raw.startswith(prefix) and raw.endswith(';'),'Invalid live display')
    v=json.loads(raw[len(prefix):-1])
    need(v['scope']=='research-display' and v['model']==MODEL,'Scope mismatch')
    config=json.loads((F/'journal_scope.json').read_bytes())
    batch=json.loads(digest(F/'replay.json',config['replay_sha256']).read_bytes())
    source=[r for z in batch for r in z['rows']]
    need(len(source)==39 and all(r['kind']=='replay' for r in source),'Missing reconstructed starts')
    for p in sorted((F/'hours').glob('????????T??Z.json')):
        use=json.loads(p.read_bytes())
        need(use['model']==MODEL and use['scope']==config['scope'],'Unexpected issue file')
        for r in use['rows']:
            need(utc(r['start']).strftime('%Y%m%dT%HZ.json')==p.name and r['kind'] in ['live','missed'],'Unexpected hour')
            source.append(r)
    recovered={}
    recovery_dir=F/'recovered'
    if recovery_dir.exists():
        need(recovery_dir.is_dir() and recovery_dir.resolve()==recovery_dir,'Invalid recovery directory')
        for p in sorted(recovery_dir.glob('????????T??Z_*.json')):
            r=json.loads(p.read_bytes())
            need(r.get('scope')=='Display-only reconstruction. Never an on-time issue or trial observation.' and
                 r.get('model')==MODEL and r.get('kind')=='reconstructed' and r.get('original_kind')=='missed',
                 'Unexpected reconstructed issue')
            key=(r['symbol'],stamp(r['start']))
            need(r['symbol'] in ('EURUSD','USDCAD','XAUUSD') and key not in recovered and
                 r.get('source') in ('MT5','Dukascopy') and r.get('high')==(r['score']>=r['cutoff']),
                 'Invalid reconstructed issue')
            recovered[key]=r
    missing_keys={(r['symbol'],stamp(r['start'])) for r in source if r['kind']=='missed'}
    need(set(recovered).issubset(missing_keys),'Reconstruction has no matching missed issue')
    expected={(r['symbol'],r['utc']) for r in read(R/'Shadow_trial/frozen/hours.csv') if r['schedule']=='scheduled' and utc(config['firstLiveHour'])<=utc(r['utc'])<=utc(v['time'])-dt.timedelta(seconds=120)}
    mapped=[(r['symbol'],stamp(r['start'])) for r in source]
    need(len(mapped)==len(set(mapped)) and {(s,stamp(t)) for s,t in expected}.issubset(set(mapped)),'Missing scheduled entries or duplicates')
    out=[]
    for r in source:
        sym=r['symbol'];start=utc(r['start']);delay=(utc(r['computed'])-start).total_seconds()
        if r['kind']=='missed':need(r.get('score') is None,'A missed hour cannot be scored')
        else:
            need(utc(r['lastBar'])==start-dt.timedelta(minutes=1) and r['cutoff']==LIMITS[sym] and r['high']==(r['score']>=r['cutoff']),'Unverified issue')
            need(r['kind']=='replay' or 0<=delay<120,'Late issue')
        out.append([sym,'MT5',{'live':'Live','missed':'Missed','replay':'Reconstructed'}[r['kind']],stamp(r['start']),r.get('score'),LIMITS[sym],r.get('benchmark'),'scheduled',r.get('reason','scored'),r['computed']])
        recovered_row=recovered.get((sym,stamp(r['start']))) if r['kind']=='missed' else None
        if recovered_row:
            need(recovered_row['cutoff']==LIMITS[sym] and
                 utc(recovered_row['lastBar'])==start-dt.timedelta(minutes=1) and
                 recovered_row['high']==(recovered_row['score']>=recovered_row['cutoff']),
                 'Reconstructed score failed validation')
            why='Recovered after outage; original issue missed its deadline'
            if r.get('reason'):
                why+=' ('+r['reason']+')'
            out.append([sym,recovered_row['source'],'Reconstructed',stamp(r['start']),recovered_row['score'],
                        recovered_row['cutoff'],recovered_row['benchmark'],'scheduled',why,recovered_row['computed']])
    retrospective=F/'retrospective'
    if retrospective.exists():
        need(retrospective.is_dir() and retrospective.resolve()==retrospective,'Invalid retrospective directory')
        retrospective_keys=set()
        for p in sorted(retrospective.glob('????????T??Z_*.json')):
            r=json.loads(p.read_bytes())
            need(r.get('scope')=='Historical feature reconstruction only. Not an issued alert, missed observation, or trial input.' and
                 r.get('model')==MODEL and r.get('kind')=='retrospective' and
                 r.get('original_kind')=='not_recorded','Unexpected retrospective forecast')
            sym=r.get('symbol');start=utc(r['start'])
            key=(sym,stamp(r['start']))
            need(sym in LIMITS and key not in retrospective_keys and
                 p.name==start.strftime('%Y%m%dT%HZ')+'_'+sym+'.json' and
                 r.get('source') in ('MT5','Dukascopy') and
                 r.get('cutoff')==LIMITS[sym] and type(r.get('score')) in (int,float) and
                 0<=r['score']<=1 and r.get('high')==(r['score']>=r['cutoff']) and
                 r.get('benchmark') is not None and 0<=r['benchmark']<=1 and
                 utc(r['end'])-start==dt.timedelta(hours=6) and
                 start.minute==0 and start.second==0 and start.microsecond==0 and
                 utc(r['lastBar'])==start-dt.timedelta(minutes=1) and
                 utc(r['computed'])>=start and
                 all(isinstance(r.get(field),str) and len(r[field])==64 and
                     all(c in '0123456789abcdef' for c in r[field].lower())
                     for field in ('inputHash','sourceHash','calendarHash')) and
                 isinstance(r.get('calendarSources'),list) and r['calendarSources'] and
                 isinstance(r.get('events'),dict),
                 'Invalid retrospective forecast')
            retrospective_keys.add(key)
            out.append([sym,r['source'],'90-day retrospective',stamp(r['start']),r['score'],
                        r['cutoff'],r['benchmark'],'scheduled','Retrospective; not issued',r['computed']])
    return v,out
def export_csv(records):
    stream=io.StringIO(newline='')
    w=csv.writer(stream)
    w.writerow(HEADER+['end_utc','start_eat','end_eat','at_or_above','gap_pp','scope'])
    for r in records:
        t=utc(r[3]);end=t+dt.timedelta(hours=6)
        high=('Yes' if crosses(r) else 'No') if r[4]!=None and r[5]!=None else ''
        w.writerow(r+[end.isoformat(),t.astimezone(EAT).isoformat(),end.astimezone(EAT).isoformat(),high,round(100*(r[4]-r[5]),8) if high else '','Research only'])
    return '\ufeff'+stream.getvalue()
def build():
    levels.locked()
    history=archive()
    v,issues=active()
    combined=sorted(issues+history,key=lambda r:r[3],reverse=True)
    need(len({(r[0],r[1],r[2],r[3]) for r in combined})==len(combined),'Duplicate record')
    study=json.loads((OUT/'study/summary.json').read_bytes())
    need(study['selection']==sha(OUT/'study/selection.csv') and len(study['details'])==48,'Missing study')
    archive_rows=history+[row for row in issues if row[2]=='90-day retrospective']
    report=dict(schema=1,scope='research-archive',model=MODEL,time=v['time'],keys=HEADER,rows=archive_rows,study=study)
    atomic(OUT/'prediction_archive.js','window.FX_RECORDS='+packed(report)+';\n')
    atomic(OUT/'all_predictions.csv',export_csv(combined))
    atomic(OUT/'threshold_crossings.csv',export_csv([r for r in combined if r[2]!='Training' and crosses(r)]))
    for g in sorted({r[2] for r in combined}):
        rr=[r for r in combined if r[2]==g]
        print(g,len(rr),'rows',sum(r[4]!=None for r in rr),'scores',sum(map(crosses,rr)),'at cutoff or higher')
    print('Archive verified. Repeated December hours counted only once.')
    return v,combined
if __name__=='__main__':build()
