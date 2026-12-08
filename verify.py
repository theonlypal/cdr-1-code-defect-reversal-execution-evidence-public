"""Offline replay of the disclosed CDR-1 study. Python 3.11+."""
import csv,hashlib,json,subprocess,sys
from pathlib import Path
from collections import Counter,defaultdict
R=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def check():
 if not __debug__:raise RuntimeError('Run without -O.')
 src=R/'study/cdr-1';orig=json.loads((R/'original-commitments.json').read_bytes())
 assert set(orig)=={'cdr-1/'+str(p.relative_to(src)) for p in src.rglob('*') if p.is_file()}
 for n,v in orig.items():
  b=(R/'study'/n).read_bytes();assert h(b)==v['public_sha256'];assert v['transformation']!='identical' or h(b)==v['original_sha256']
 report=json.loads(subprocess.check_output([sys.executable,'-B',str(src/'frozen/verify.py')],cwd=src/'frozen'))
 assert report['fixture_oracle_comparisons']==11700 and report['verified_raw_responses']==162 and report['unique_provider_ids']==161
 plan=json.loads((src/'frozen/schedule.json').read_bytes());assert len(plan)==360
 events=[json.loads(x) for x in (src/'evidence/events.jsonl').read_bytes().splitlines()]
 source_chain=json.loads((R/'original-chain.json').read_bytes())
 assert len(source_chain)==len(events)
 prev='0'*64
 for e,entry in zip(events,source_chain):
  orig_event=dict(e);orig_event['prev']=prev;orig_event.pop('hash')
  if e['event']=='receipt':
   orig_event['receipt_sha256']=orig['cdr-1/evidence/trials/'+e['trial']+'/receipt.json']['original_sha256']
  actual=h(json.dumps(orig_event,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
  assert entry['original_hash']==actual and entry['public_hash']==e['hash'];prev=actual
 rows=list(csv.DictReader((src/'evidence/trial-results.csv').open(newline='')))
 assert Counter(x['http_status'] for x in rows)=={'200':161,'400':1}
 assert {x['model'] for x in rows if x['http_status']=='200'}=={'gpt-5.2-2025-12-11'}
 groups=defaultdict(dict);pairs=[]
 for x in rows:
  if x['http_status']=='200':
   groups[x['family'],x['variant'],x['arm']][x['state']]=x['kind']=='V0' if x['state'] in ('clean','repaired') else x['finding']=='TP'
 for f,v in sorted({(f,v) for f,v,a in groups}):
  a,b=(groups[f,v,arm] for arm in ('A','B'))
  if len(a)==len(b)==3:
   pairs.append({'family':f,'variant':v,'ordinary_success':all(a.values()),'condition_directed_success':all(b.values())})
 assert len(pairs)==26 and sum(p['ordinary_success'] for p in pairs)==0 and sum(p['condition_directed_success'] for p in pairs)==13
 return {'scheduled':len(plan),'completed_http_200':161,'http_400':1,'unattempted':198,'paired_triplets':pairs,'model':'gpt-5.2-2025-12-11','registered_replay':report}
if __name__=='__main__':
 result=check()
 if '--derive' in sys.argv:print(json.dumps(result,sort_keys=True,indent=2))
 else:
  assert result==json.loads((R/'results.json').read_bytes())
  print('Verified 360 scheduled slots, 162 original request/response pairs, all 26 complete paired triplets and original chain commitments.')
