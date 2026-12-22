"""Build two distinct archives without crawling the user's folder or the Git history."""
from pathlib import Path
import os, tempfile, zipfile, hashlib, re, json, datetime as dt
from records import D, OUT, need, atomic, packed, sha

EXPORT=D.parent/'FX Journal Exports'
PUBLIC=('index.html alerts.html forecasts.html history.html study.html expiries.html expiry-2026-12-21.html '
        'alerts.js desk.js desk.css expiry.js journal.css journal.js records.js records.css '
        'daily.js data/expiry_boards.js PROTOCOL_daily_expiries.md daily_registration.json DAILY_GUIDE.md '
        'README.md START_HERE.md PROTOCOL_expiry_research.md expiry_registration.json').split()
PUBLIC.append('Understanding the Model.md')
PUBLIC+=['data/'+f for f in ('snapshot.js comparisons_holm.csv non_event_comparison.csv release_calendar.csv '
    'PROTOCOL_USDCAD_V2.md timing_2024.csv POWER_NOTE.md proposal_manifest.json planning_checks.json '
    'PROTOCOL_COPRIMARY_V3.md broad_timing_2024.csv broad_calendar_2024.csv power_2025.csv '
    'comparison_inventory.md scope.md').split()]
def snapshot(v):
    def read(n):return (D/n).read_text('utf-8')
    style=read('journal.css')+'\n'+read('desk.css')+'\n'+read('records.css')
    rows=[dict(r) for r in v['rows']]
    recovery_file=OUT/'recovered_forecasts.js'
    if recovery_file.is_file():
        raw=recovery_file.read_text(encoding='utf8').strip()
        prefix='window.FX_RECOVERED_FORECASTS='
        need(raw.startswith(prefix) and raw.endswith(';'),'Invalid recovered forecast export')
        recovered=json.loads(raw[len(prefix):-1])
        need(recovered.get('schema')==1 and recovered.get('model')==v['model'] and
             recovered.get('scope')=='Display-only reconstruction. Never an on-time issue or trial observation.',
             'Recovered forecast scope mismatch')
        by_key={(r['symbol'],r['start']):r for r in recovered['rows']}
        need(len(by_key)==len(recovered['rows']),'Duplicate recovered forecast')
        missed={(row['symbol'],row['start']) for row in rows if row['kind']=='missed'}
        rows.extend(row for key,row in by_key.items() if key in missed)
    info={'time':v['time'],'model':v['model'],'rows':rows}
    script=('window.FX_SAVED=true;\n'+read('private/prediction_archive.js')+
            'window.FX_GET_ISSUES=()=>('+packed(info)+');\n'+read('expiry.js')+'\n'+read('records.js')+
            '\n'+read('private/expiries/journal.js')+'\n'+read('daily.js'))
    need('</script' not in script.lower() and '</style' not in style.lower(),'Unexpected markup')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>FX Research Journal · Private snapshot</title>
<style>{style}</style></head><body data-report>
<main><header><div><small>PRIVATE &nbsp; / &nbsp; OFFLINE SNAPSHOT</small><h1>FX Research Journal</h1></div><div class="dInline">
<a href="#history">All predictions</a><a href="#expiries">Daily expiries</a><a href="#study">Strike study</a></div></header>
<p>Saved feed timestamp {v['time']} UTC offset shown. Research only. No trading, live connection or trial decisions.</p>
<button id="refresh" hidden>Refresh</button><section class="page" id="history"></section>
<h1>Daily expiries</h1><section class="page" id="expiries"></section>
<h1 style="margin:36px 0 18px">Strike study</h1><section class="page" id="study"><div id="dailyStudy"></div><div id="archiveStudy"></div></section>
<footer>Private · Exploratory · <a href="#history">Back to predictions</a></footer></main>
<script>{script}</script></body></html>'''
def write_zip(file,items):
    fd,name=tempfile.mkstemp(dir=EXPORT,suffix='.tmp');os.close(fd)
    tmp=Path(name)
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for child,content in items.items():
                need(not Path(child).is_absolute() and '..' not in Path(child).parts and '.git' not in child,'Unsafe name')
                z.writestr(child,content)
        with zipfile.ZipFile(tmp) as z:
            need(z.testzip() is None and len(z.namelist())==len(items),'ZIP verification')
        need(not file.is_symlink(),'Check ZIP location')
        os.replace(tmp,file)
    finally:tmp.unlink(missing_ok=True)
    return dict(files=len(items),sha256=sha(file),size_bytes=file.stat().st_size)
def package(v):
    EXPORT.mkdir(exist_ok=True)
    need(EXPORT.resolve()==EXPORT,'Check export location')
    open_files={name:(D/name).read_bytes() for name in PUBLIC}
    open_files['index.html']=open_files['index.html'].replace(b'<body>',b'<body data-public>')
    for name,raw in open_files.items():
        need(not name.startswith('private/') and not (D/name).is_symlink(),'Private asset')
        need(not re.search(rb'(?i)(?:[a-z]:[\\/]+Users[\\/]|db-[a-z0-9]{20,}|api[_-]?key\s*[:=]|password\s*[:=]|-----BEGIN .*PRIVATE KEY|gh[pousr]_[a-z0-9]{20,}|window\.FX_RECORDS=\{)',raw),'Unexpected private material')
        need(all(str(r['score']).encode() not in raw for r in v['rows'] if r['kind']=='live' and len(str(r['score']))>=14),'Raw live score')
    private={'index.html':snapshot(v),'PROTOCOL_expiry_research.md':open_files['PROTOCOL_expiry_research.md'],
        'expiry_registration.json':open_files['expiry_registration.json']}
    for f in ('all_predictions.csv','threshold_crossings.csv','study/selection.csv','study/paired_paths.csv',
            'study/nearby_levels.csv','study/selection_lock.json','study/board_review.csv','study/results_lock.json'):
        private['private/'+f]=(OUT/f).read_bytes()
    for f in ('PROTOCOL_daily_expiries.md','daily_registration.json','DAILY_GUIDE.md'):
        private[f]=open_files[f]
    for f in ('boards.csv','level_paths.csv','windows.csv'):
        private['private/expiries/'+f]=(OUT/'expiries'/f).read_bytes()
    for page in (OUT/'expiries').glob('????-??-??/report.html'):
        need(page.resolve()==page and re.fullmatch(r'\d{4}-\d{2}-\d{2}',page.parent.name),'Report path')
        private[page.relative_to(D).as_posix()]=page.read_bytes()
    files={'FX Journal - Public.zip':open_files,'FX Journal - PRIVATE.zip':private}
    manifest={name:write_zip(EXPORT/name,vv) for name,vv in files.items()}
    atomic(EXPORT/'ZIP verification.json',json.dumps(dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        snapshot_utc=v['time'],archives=manifest),indent=2)+'\n')
    print('Verified public and private archives in FX Journal Exports.')
    return manifest
