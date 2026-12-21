"""Offline checks. No network, credentials, broker, scheduler or trial writes."""
import datetime as dt
import json
import sys
import unittest

import daily_board as db
import daily_study as ds
from records import D, LIMITS, sha

class Timing(unittest.TestCase):
    def setUp(self):
        self.b=dict(date='2027-03-15',cut='2027-03-15T14:00:00Z',url='https://investinglive.com/orders/example/',
                    published='2027-03-15T06:07:00Z',modified='2027-03-15T06:08:00Z',captured='2027-03-15T06:30:00Z',
                    checked='2027-03-15T08:59:59Z',coverage='complete',source_sha256='a'*64,
                    levels=[['EURUSD','1.1000','EUR','2bn'],['EURUSD','1.1090','EUR','500m'],
                            ['USDCAD','1.4200','USD','590m']])
        self.r=dict(start='2027-03-15T09:00:00Z',end='2027-03-15T15:00:00Z',kind='live',symbol='EURUSD',
                    computed='2027-03-15T09:00:39Z',lastBar='2027-03-15T08:59:00Z',score=LIMITS['EURUSD'],
                    cutoff=LIMITS['EURUSD'],high=True,bid=1.1010,move=0.002)
        self.now=db.instant('2027-03-15T09:03:00Z')
    def run_case(self,**kwargs):
        return ds.decide(self.b,dict(self.r,**kwargs),self.now,True)
    def test_source(self):
        text=('<title>FX option expiries for 15 March 10am New York cut</title>'+
              '{"datePublished":"2027-03-15T05:15:00Z","dateModified":"2027-03-15T05:20:00Z"}'+
              '<div data-ref="article-body"><p>EUR/USD</p><li>1.1000 (EUR 1.1 bn)</li>'+
              '<img src="https://investinglive.com/cms/media/images/FXO%20150327.jpg?width=1024">'+
              '<img src="https://investinglive.com/cms/media/images/FXO%20160327.jpg"></div>')
        d=dt.date(2027,3,15)
        src,words=db.article(d,text.encode(),self.now)
        self.assertEqual(len(src['images']),1)
        self.assertEqual(db.propose(words),[['EURUSD','1.1000','EUR','1.1bn']])
        for broken in (text.replace('2027-','2026-'),text.replace('15 March','16 March'),text.replace('10am','9am')):
            with self.assertRaises(RuntimeError):
                db.article(d,broken.encode(),self.now)
        for bad in ('https://other.invalid/orders/a','http://investinglive.com/orders/a','https://investinglive.com.other.invalid/orders/a'):
            with self.assertRaises(RuntimeError):
                db.accepted_link(bad)
    def test_dst(self):
        for date,hour in (('2027-03-12',15),('2027-03-15',14),('2027-03-29',14),('2027-11-08',15)):
            self.assertEqual(db.cut(date).hour,hour)
    def test_crossing(self):
        a=self.run_case()
        self.assertEqual(a['decision'],'Matched')
        self.assertEqual(len(a['levels']),2)
        self.assertEqual(a['levels'][0]['mirror'],'1.10200')
        self.assertFalse(a['levels'][1]['near'])
        self.assertEqual(db.instant(a['from_utc']).minute,1)
        self.assertEqual(self.run_case(score=LIMITS['EURUSD']-1e-12,high=False)['decision'],'Below cutoff')
        self.assertEqual(self.run_case(kind='replay')['decision'],'Reconstructed')
        self.assertEqual(self.run_case(kind='missed',score=None)['decision'],'Missed forecast')
        second=ds.decide(self.b,self.r,self.now,False)
        self.assertFalse(any(a['mirror'] for a in second['levels']))
        self.assertEqual(ds.decide(self.b,self.r,db.instant(self.b['cut']),True)['origin'],'Late selection')
        self.assertFalse(ds.decide(None,self.r,self.now,True)['levels'])
    def test_bad_clock(self):
        for update in (dict(computed='2027-03-15T09:02:00Z'),dict(lastBar=self.r['start']),
                       dict(start='2027-03-15T08:00:00Z',end=self.b['cut']),dict(start=self.b['cut']),
                       dict(symbol='XAUUSD'),dict(cutoff=.5),dict(high=False)):
            with self.assertRaises(RuntimeError):
                self.run_case(**update)
    def test_availability(self):
        for k in ['modified','checked','captured','published']:
            self.assertEqual(ds.decide(dict(self.b,**{k:'2027-03-15T09:00:01Z'}),self.r,self.now,True)['levels'],[])
        self.b['coverage']='partial'
        self.assertEqual(self.run_case()['decision'],'Incomplete board')
        self.b['coverage']='complete'
        self.b['levels'].append(['EURUSD','1.1022','EUR','2bn'])
        self.assertEqual(self.run_case()['levels'][0]['role'],'Mirror overlaps')
        self.assertEqual(self.run_case(bid=1.1001)['levels'][0]['role'],'Already in zone')
    def test_outcome(self):
        w=self.run_case()
        a=int(db.instant(w['start']).timestamp())
        t=a+60
        end=int(db.instant(w['cut']).timestamp())
        path={k:[110100]*4 for k in range(a-60,end,60)}
        def result():
            return ds.evaluate(w,path)['levels'][0]
        self.assertEqual(result()['reaction'],'Untouched')
        path[a]=[110100,110200,109900,110100]
        path[end]=[110100,110200,109900,110100]
        self.assertEqual(result()['reaction'],'Untouched')
        path[t]=[110025,110030,110008,110020]
        path[t+60]=[110020,110050,110010,110045]
        self.assertEqual(result()['reaction'],'Bounce')
        path[t+60]=[110020,110030,109950,109950]
        self.assertEqual(result()['reaction'],'Through')
        path[t+60]=[110020,110050,109950,109950]
        self.assertEqual(result()['reaction'],'Ambiguous')
        path[t]=[110100,110100,110002,110010]
        self.assertEqual(result()['reaction'],'Ambiguous')
        path[t]=[110005,110010,110000,110005]
        self.assertEqual(result()['reaction'],'Censored')
        del path[t+60]
        self.assertEqual(result()['reason'],'Missing bid minutes')
        self.assertFalse(result()['paired'])
    def test_public(self):
        text=(D/'data/expiry_boards.js').read_text('utf8')
        self.assertTrue(text.startswith('window.FX_PUBLIC_BOARDS='))
        boards=json.loads(text.split('=',1)[1].strip()[:-1])
        self.assertEqual(len(boards),8)
        self.assertEqual(sum(len(b['levels']) for b in boards),151)
        for b in boards:
            self.assertEqual(set(b),set('date published modified cut url images coverage spots levels'.split()))
            self.assertEqual(db.instant(b['cut']),db.cut(b['date']))
            self.assertEqual(db.instant(b['published']).astimezone(db.NY).date().isoformat(),b['date'])
            db.accepted_link(b['url'])
            db.normalize({k:b.get(k) for k in ('date','source_sha256','coverage','spots','levels')})

def private_checks():
    db.rules()
    prefix=json.loads((db.ROOT/'journal.js').read_text('utf8').split('=',1)[1].strip()[:-1])
    for b in prefix['boards']:
        if not b.get('url'):
            continue
        folder=db.ROOT/b['date']
        db.verify_source(folder)
        assert b==db.checked_board(b['date'])
        report=(folder/'report.html').read_text('utf8')
        assert b['url'] in report and 'probability' not in report and 'window.FX_' not in report
    sel=[r for r in prefix['windows'] if r['date']==ds.EXAMPLE and r['decision']=='Matched']
    assert len(sel)==4 and all(q['origin']=='Replay' for q in sel)
    assert len([q for q in prefix['levels'] if q['date']==ds.EXAMPLE])==44
    for f in db.ROOT.glob('????-??-??/outcomes/*.json'):
        p=f.parent.parent/'windows'/f.name
        w=db.read(p)
        result=db.read(f)
        assert result['selection']==sha(p)
        assert result['protocol']==db.RULE
        if result['observed_bars']:
            assert ds.evaluate(w,{int(k):r for k,r in result['observed_bars'].items()})['levels']==result['levels']
    early=sorted(sel,key=lambda r:r['start'])[0]
    a=[q for q in prefix['levels'] if q['selection']==early['selection'] and q['near']]
    b=[q for q in ds.read(ds.OUT/'study/nearby_levels.csv') if q['date']==ds.EXAMPLE and q['symbol']=='EURUSD']
    assert len(a)==len(b)==4
    assert {(float(q['strike']),q.get('touch',''),q['reaction']) for q in a}=={(float(q['level']),q['touch'],q['reaction']) for q in b}
    print('Evidence and sealed paths checked. First replay window agrees with the original four nearby levels.')

if __name__=='__main__':
    if '--local' in sys.argv:
        sys.argv.remove('--local')
        private_checks()
    unittest.main()
