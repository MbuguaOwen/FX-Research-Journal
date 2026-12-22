"""One manual refresh. No account arguments, credential storage or notifications."""
import argparse, datetime as dt, hashlib, json, os, subprocess, sys, time
from pathlib import Path
from records import D, OUT, F, R, digest, sha, need, build, atomic, packed
import review_levels as research
from package_journal import package
HOLD=R/'TRIAL_HOLD_20261221'
TRIAL=R/'Shadow_trial'
PY=Path(sys.executable)
QUIET=getattr(subprocess,'CREATE_NO_WINDOW',0)
def checked_process(script,*args):
    r=subprocess.run([str(PY),'-E','-s','-B',str(script),*args],cwd=script.parent,capture_output=True,
                     text=True,timeout=85,creationflags=QUIET)
    need(r.returncode==0,'Cannot verify '+script.name)
def terminal_count():
    import csv
    tasklist=Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
    run=subprocess.run([str(tasklist),'/FI','IMAGENAME eq terminal64.exe','/NH','/FO','CSV'],timeout=12,
        capture_output=True,creationflags=QUIET,check=True)
    return sum(row[0].lower()=='terminal64.exe' for row in csv.reader(run.stdout.decode('utf8','replace').splitlines()) if row)
def preflight():
    need(D.name=='FX Research Journal' and OUT.is_dir() and OUT.resolve()==OUT and F.resolve()==F,'Incorrect local project')
    digest(F/'forecast_feed.py','597e5bb24326a4ceecf88a83d07c23902a44800e979f603654ba82556c8310f5')
    need(sha(F/'forecast_feed.py')==sha(D/'tools/forecast_feed.py'),'Local worker differs from repository')
    digest(HOLD/'refresh.py','ef7ced27dff56fb156804cda8e39c06dbc5442545f84ba4efee805c74dc21906')
    digest(HOLD/'alert_feed.py','9d79da79e17d45ddad5090203cd129864192bbe61483895431d688c32fcaa5fa')
    need(sha(D/'tools/alert_feed.py')==sha(HOLD/'alert_feed.py'),'Check alert reader')
    sys.path.insert(0,str(F))
    import forecast_feed as worker
    worker.guard()
    need(not (HOLD/'STOP_ALERTS').exists(),'Alert reader paused')
    return worker
def investor_check(worker):
    cfg=worker.obj(TRIAL/'frozen/broker.json')
    app=Path(cfg['terminal'])
    need(app.name.lower()=='terminal64.exe' and app.is_absolute() and app.resolve()==app and
         cfg['server']=='EGMSecurities-Demo' and sha(app)==cfg['terminal_digest'],'Check verified terminal')
    count=terminal_count()
    if count>1:
        print('Several terminals are open. Investor access is unverified.')
        return False
    if count==0:
        print('Opening the verified MT5 installation once. Sign in privately with investor access if prompted.',flush=True)
        # Interactive terminal explicitly requested by the owner. No login or password argument.
        subprocess.Popen([str(app)],cwd=app.parent,close_fds=True,stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    else:print('Existing MT5 process found. Checking investor access.')
    sys.path.insert(0,str(TRIAL))
    from feed import connect
    for index in range(20 if not count else 3):
        try:
            if worker.stopped():return False
            with connect() as (proof,read):
                good=proof['demo'] and proof['investor'] and not proof['account_trading'] and not proof['algo_trading']
                if good:
                    # On a fresh launch the terminal may need time to load the newest bars.
                    # This check never calculates, writes or replaces a past forecast.
                    last=int(time.time())//60*60-60
                    import model
                    for symbol in worker.PAIRS:
                        if model.market(symbol,model.date(last)):
                            read(symbol,last-3*3600,last)
            if good:
                print('Demo investor session verified. Account and algorithmic trading are disabled.')
                return True
        except Exception:
            pass
        if index>1 and terminal_count()==0:break
        time.sleep(2)
    print('No verified investor session. Keep MT5 open, sign in privately and run the check again.')
    return False

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--offline',action='store_true',help='Only verify and rebuild local archives. Never start or read MT5.')
    ap.add_argument('--no-browser',action='store_true',help='Leave the browser closed.')
    args=ap.parse_args()
    print('FX Research Journal | Read-only refresh | Trial held',flush=True)
    status='Offline archive only';ok=False;recovery=None
    problems=[]
    worker=preflight()
    if not args.offline:
        try:ok=investor_check(worker)
        except Exception as ex:
            problems.append('Investor access check '+type(ex).__name__)
        if not worker.stopped():
            try:
                # The writer uses exclusive hourly files. A second writer cannot revise an issue.
                checked_process(F/'forecast_feed.py','--tick')
            except Exception as ex:problems.append('Forecast service '+type(ex).__name__)
        if not worker.stopped():
            try:
                sys.path.insert(0,str(TRIAL))
                import model
                from feed import connect
                from recover_forecasts import run as recover
                recovery=recover(worker,connect,model)
                print('Outage recovery |',recovery['recovered'],'reconstructed |',
                      recovery['unavailable'],'still unavailable')
            except Exception as ex:
                problems.append('Forecast recovery '+type(ex).__name__)
    for path,params in [(HOLD/'refresh.py',()),(HOLD/'alert_feed.py',()),(D/'tools/alert_feed.py',('--history',)),(D/'tools/build.py',('--check',)),(D/'tools/build_expiry.py',('--check',))]:
        try:checked_process(path,*params)
        except Exception as ex:problems.append(path.name+' '+type(ex).__name__)
    print('Checking registered strike research and full forecast archive.',flush=True)
    lock=research.locked()
    for name,checksum in json.loads((OUT/'study/results_lock.json').read_text())['files'].items():
        digest(OUT/'study'/name,checksum)
    v,records=build()
    # Rebuild the journal even when the source is missing or there are no high windows.
    import daily_study
    recent=daily_study.run('export' if args.offline else 'tick')
    print('Expiry register |',recent['boards'],'boards |',recent['paths'],'strike rows |',recent['waiting'],'waiting for bars')
    if not args.offline:
        import daily_board
        today=daily_board.day_here()
        if today.weekday()<5 and str(today)>=daily_study.FIRST and daily_board.now().astimezone(daily_board.EAT).hour>=12:
            b=daily_board.checked_board(str(today))
            if not b or b['coverage']!='complete':
                problems.append('No complete board for today. See Daily expiries.')
    package(v)
    live=[r for r in records if r[2]=='Live']
    missed=[r for r in records if r[2]=='Missed']
    recovered=[r for r in records if r[2]=='Reconstructed']
    utc=dt.datetime.now(dt.timezone.utc)
    age=(utc-dt.datetime.fromisoformat(v['time'])).total_seconds()
    if not args.offline:
        active=set(v.get('current',[]))
        fresh={k for k,r in v.get('quotes',{}).items()
               if -15<=(utc-dt.datetime.fromisoformat(r['asOf'])).total_seconds()<=180}
        valid=ok and -15<=age<=180 and v['state'] in ('verified','outside schedule') and active<=fresh
        status='Verified investor access' if valid else 'Check MT5 and sign-in'
        if not valid:problems.append('Live data unavailable or stale')
    if problems:print('Attention needed | '+' | '.join(problems))
    receipt={'checked_utc':utc.isoformat(timespec='seconds'),'status':status,'last_feed_utc':v['time'],
        'feed_state':v['state'],'archived_rows':len(records),'issued':len(live),'missed':len(missed),
        'reconstructed':len(recovered),'recovery_unavailable':recovery['unavailable'] if recovery else None,
        'latest_issue_utc':live[0][9] if live else None,'study_selection':lock['files']['selection.csv'],
        'problems':problems,'scope':'research only','trial_started':False}
    atomic(OUT/'update_status.json',json.dumps(receipt,indent=2)+'\n')
    print('Status |',status,'| Last feed check',v['time'],'| No orders or model alerts.')
    print('On-time missed status is preserved; recovered scores are separate and excluded from the trial.')
    if not args.no_browser:os.startfile(str(D/'index.html'))
    return 1 if problems else 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as error:
        print('Refresh stopped safely.',str(error)[:160] if isinstance(error,RuntimeError) else type(error).__name__)
        sys.exit(2)
