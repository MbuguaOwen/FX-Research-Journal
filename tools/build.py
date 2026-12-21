"""Rebuild public historical material using a strict input allowlist. Standard library only."""
import sys,pathlib,hashlib,json,csv,re,shutil,datetime as dt
ROOT=pathlib.Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
def read(p):
 with p.open(encoding='utf8',newline='') as fp:return list(csv.DictReader(fp))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sealed='ed9a68b56db4550b13b155331dd16a7b9dfba79fa9a076b87e4b7bf5f0776d4d'
files=['comparisons_holm.csv','non_event_comparison.csv','release_calendar.csv','PROTOCOL_USDCAD_V2.md','timing_2024.csv','comparison_inventory.md','scope.md']
def allow(text):
 if re.search(r'(?i)(?:[a-z]:[\\/]+Users[\\/]|db-[A-Za-z0-9]{20,}|bearer [A-Za-z0-9._-]{15,}|api[_-]?key\s*[:=]|password\s*[:=]|-----BEGIN .*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{20,})',text):
  raise ValueError('Private material detected. No public export.')
def compact(p,cols):
 return [{k:r[k] for k in cols.split()} for r in read(p)]
def main():
 if '--check' not in sys.argv:
  src=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.parent/'Expansion Review and Shadow'
  retro=src/'RETROSPECTIVE_REPLAY';n=retro/'NON_EVENT_2025';event=retro/'EVENT_REVIEW_2025'
  if not n.is_dir():raise SystemExit('Use the included data snapshot or supply the local research directory.')
  assert sha(n/files[3])==sealed
  for k in files:allow((n/k).read_text(encoding='utf8'))
  payload=dict(study='2025',version=2,protocol=sealed,paired=read(n/files[1]),family=read(n/files[0]),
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
 for f in files+['snapshot.js']:
  allow((DATA/f).read_text(encoding='utf8'))
 assert sha(DATA/'PROTOCOL_USDCAD_V2.md')==sealed
 assert sha(DATA/'timing_2024.csv')=='68ea3b01dc5699d90ee36bca86299fad87f2efa4e260922fe38ccf4574adbd42'
 assert len(read(DATA/files[0]))==246
 print('Aggregate snapshot checked. No local journal or investor records included.')
if __name__=='__main__':main()
