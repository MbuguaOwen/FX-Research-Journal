"""Rebuild public historical material using a strict input allowlist. Standard library only."""
import sys,pathlib,hashlib,json,csv,re,shutil,datetime as dt
ROOT=pathlib.Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
def read(p):
 with p.open(encoding='utf8',newline='') as fp:return list(csv.DictReader(fp))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sealed='ed9a68b56db4550b13b155331dd16a7b9dfba79fa9a076b87e4b7bf5f0776d4d'
draft='5ed4a9bfc3601a78c68d9110f87881ac3fbd06d5e0b06a4f1296d1e30efbbf26'
manifest='01d177665cda33ad54f8a8a7dce0e87a4a1389c946d9fc4cc7fb8addc51195c7'
files=['comparisons_holm.csv','non_event_comparison.csv','release_calendar.csv','PROTOCOL_USDCAD_V2.md',
 'timing_2024.csv','comparison_inventory.md','scope.md','PROTOCOL_COPRIMARY_V3.md','broad_timing_2024.csv',
 'broad_calendar_2024.csv','power_2025.csv','POWER_NOTE.md','proposal_manifest.json','planning_checks.json']
def validate(folder):
 info=folder/'proposal_manifest.json'
 assert sha(info)==manifest
 audit=json.loads(info.read_text(encoding='utf8'))
 assert audit['trial']=='ON HOLD' and not audit['approval_received'] and not audit['applied']
 assert audit['v2_status']==audit['v3_status']=='UNAPPROVED'
 assert audit['v2_sha256']==sealed and audit['v3_sha256']==draft
 assert sha(folder/'PROTOCOL_COPRIMARY_V3.md')==draft
 for f in files:
  if f!=info.name:assert sha(folder/f)==audit['artifacts'][f],f
  allow((folder/f).read_text(encoding='utf8'))
 rows=read(folder/'comparisons_holm.csv')
 assert len(rows)==len({r['comparison_id'] for r in rows})==246
 assert all('reject_05' not in r for r in rows)
 assert len(read(folder/'broad_timing_2024.csv'))==720 and len(read(folder/'broad_calendar_2024.csv'))==116
 p=read(folder/'power_2025.csv')
 assert len(p)==9 and {(r['instrument'],int(r['weeks'])) for r in p}=={(s,w) for s in ('EURUSD','USDCAD','XAUUSD') for w in (12,24,52)}
def allow(text):
 if re.search(r'(?i)(?:[a-z]:[\\/]+Users[\\/]|db-[A-Za-z0-9]{20,}|bearer [A-Za-z0-9._-]{15,}|api[_-]?key\s*[:=]|password\s*[:=]|-----BEGIN .*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{20,})',text):
  raise ValueError('Private material detected. No public export.')
def compact(p,cols):
 return [{k:r[k] for k in cols.split()} for r in read(p)]
def main():
 if '--check' not in sys.argv:
  src=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.parent/'Expansion Review and Shadow'
  retro=src/'RETROSPECTIVE_REPLAY';n=retro/'PROPOSAL_V3';event=retro/'EVENT_REVIEW_2025'
  if not n.is_dir():raise SystemExit('Use the included data snapshot or supply the local research directory.')
  validate(n)
  payload=dict(study='2025',version=3,protocol=draft,prior=sealed,power=read(n/'power_2025.csv'),
    paired=read(n/'non_event_comparison.csv'),family=read(n/'comparisons_holm.csv'),
    months=read(src/'Review_v2/monthly_counts.csv'),
    annual=compact(event/'rankings.csv','instrument top_pct method eligible expansions selected hits precision_estimate recall_estimate'),
    event=compact(event/'concentration.csv','instrument universe group selected event_windows non_event_windows estimate'),
    replay=compact(retro/'summary.csv','feed instrument scope forecasts resolved censored expansions would_alert base_rate'),
    releases=read(n/'release_calendar.csv'),
    roster=compact(src.parent/'Range Expansion Lab/results.csv','instrument design test_n auc brier'))
  assert len(payload['family'])==246 and len(payload['paired'])==12
  text='window.FX_HISTORY='+json.dumps(payload,ensure_ascii=True,separators=(',',':'),allow_nan=False)+';\n'
  allow(text)
  for k in files:shutil.copyfile(n/k,DATA/k)
  (DATA/'snapshot.js').write_text(text,encoding='utf8',newline='\n')
 validate(DATA)
 assert sha(DATA/'PROTOCOL_USDCAD_V2.md')==sealed
 assert sha(DATA/'timing_2024.csv')=='68ea3b01dc5699d90ee36bca86299fad87f2efa4e260922fe38ccf4574adbd42'
 snap=(DATA/'snapshot.js').read_text(encoding='utf8')
 allow(snap)
 assert snap.startswith('window.FX_HISTORY=') and snap.rstrip().endswith(';')
 view=json.loads(snap.strip().removeprefix('window.FX_HISTORY=')[:-1])
 assert view['version']==3 and view['protocol']==draft and view['prior']==sealed
 for field,fn in {'power':'power_2025','paired':'non_event_comparison','family':'comparisons_holm','releases':'release_calendar'}.items():
  assert view[field]==read(DATA/(fn+'.csv')),field
 print('Aggregate snapshot checked. No local journal or investor records included.')
if __name__=='__main__':main()
