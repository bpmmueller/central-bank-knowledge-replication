"""Draw the frozen 54-speech validation sample and ordered reserves.
Usage: python select_larger_sample.py SOURCE_DIR PILOT_DIR COORDINATOR_DIR
No scores are printed. Input files and pilot ratings remain unchanged.
"""
from pathlib import Path
import sys,csv,json,re,random,hashlib,unicodedata,datetime,collections
import numpy as np
from openpyxl import load_workbook
src,pilot,out=map(Path,sys.argv[1:4])
assert (out/'protocol_v2.md').is_file()
assert not (out/'selection_state_DO_NOT_OPEN.json').exists()
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(s)).casefold() if c.isalnum())
def key(b,d,s):return (norm(b),str(d)[:8],norm(s))
def date8(x):
    return x.strftime('%Y%m%d') if hasattr(x,'strftime') else str(x).replace('-','').replace('/','')[:8]
def th(s):return hashlib.sha256(norm(s).encode()).hexdigest()
raw={}
w=load_workbook(src/'Full consolidated speeches 20251221(1).xlsx',read_only=True,data_only=True)
it=w['Sheet1'].iter_rows(values_only=True);hdr=next(it)
for v in it:
    if v[0] is not None:raw[int(v[0])]=dict(zip(hdr,v))
w.close()
with (src/'Full consolidated with KL second loop with controls Stata 20251229.csv').open(encoding='utf-8-sig',newline='') as f:
    reg=[r for r in csv.DictReader(f) if r['num'].strip()]
for r in reg:
    for k in ['num','date','type','threebanks','post20080915']:r[k]=int(r[k])
    for k in ['KL_base_to_row','core_cb_index_tfidf']+['Topic_'+str(i) for i in range(1,21)]:r[k]=float(r[k])
    rr=raw[r['num']]
    assert key(r['bank'],r['date'],r['speaker'])==key(rr['bank'],rr['date'],rr['speakers']),r['num']
w=load_workbook(src/'Australia NZ Canada BOE FED ECB curated(1).xlsx',read_only=True,data_only=True)
it=w.active.iter_rows(values_only=True);hdr=next(it)
cur=[dict(zip(hdr,v)) for v in it if v[0] is not None];w.close()
with (src/'Full consolidated speeches 20251221.csv').open(encoding='utf-8-sig',newline='') as f:
    old=[r for r in csv.DictReader(f) if r['num'].strip()]
curkeys={key(r['bank'],date8(r['date']),r['speaker']) for r in cur}
curhashes={th(r['text']) for r in cur if r.get('text')}
oldkeys={key(r['bank'],r['date'],r['speakers']) for r in old if r['type']=='1'}
pilotkey=json.loads((pilot/'score_key_DO_NOT_OPEN_YET.json').read_text(encoding='utf-8'))
pilotids={r['num'] for r in pilotkey}
benchmark=set()
for r in reg:
    rr=raw[r['num']]
    if r['type']==1 or rr['type']==1 or key(r['bank'],r['date'],r['speaker']) in curkeys|oldkeys or th(rr.get('text') or '') in curhashes:
        benchmark.add(r['num'])
forbidden=curhashes|{th(raw[n].get('text') or '') for n in benchmark|pilotids}
counts=collections.Counter();eligible=[];seen=set()
for r in sorted(reg,key=lambda x:x['num']):
    if r['threebanks']!=1 or r['core_cb_index_tfidf']<.2:continue
    counts['historical_policy_sample']+=1
    text=str(raw[r['num']].get('text') or '').strip();hh=th(text)
    if r['num'] in benchmark:counts['benchmark_id_excluded']+=1;continue
    if r['num'] in pilotids:counts['pilot_id_excluded']+=1;continue
    if hh in forbidden:counts['benchmark_or_pilot_normalized_duplicate_excluded']+=1;continue
    if not text:counts['missing_text']+=1;continue
    if len(text.split())<500:counts['below_500_words']+=1;continue
    if len(text)>=32767:counts['potential_excel_cap']+=1;continue
    if hh in seen:counts['other_normalized_duplicate_excluded']+=1;continue
    seen.add(hh)
    keep={k:r[k] for k in ['num','bank','date','speaker','post20080915','KL_base_to_row','core_cb_index_tfidf']}
    keep.update(word_count=len(text.split()),character_count=len(text),raw_text_sha256=hashlib.sha256(text.encode()).hexdigest(),normalized_text_sha256=hh,dominant_topic=max(range(1,21),key=lambda i:r['Topic_'+str(i)]))
    eligible.append(keep)
rng=random.Random(2026120154);queues={};selected=[];strata=[]
for bank in ['fed','ecb','boe']:
    for post in [0,1]:
        group=[r for r in eligible if r['bank']==bank and r['post20080915']==post]
        q1,q2=np.quantile([r['KL_base_to_row'] for r in group],[1/3,2/3])
        groups={'lower':[],'middle':[],'upper':[]}
        for r in group:
            band='lower' if r['KL_base_to_row']<=q1 else 'middle' if r['KL_base_to_row']<=q2 else 'upper'
            rr=dict(r,band=band,cell=f'{bank}_{post}_{band}')
            groups[band].append(rr)
        for band,pool in groups.items():
            assert len(pool)>=3
            rng.shuffle(pool)
            cell=f'{bank}_{post}_{band}'
            queues[cell]=pool
            for position,r in enumerate(pool[:3]):selected.append(dict(r,reserve_position=position,status='pending_quality_review'))
            strata.append(dict(bank=bank,post=post,band=band,eligible=len(pool),selected=3))
rng.shuffle(selected)
for i,r in enumerate(selected,1):r['qa_id']=f'Q{i:03}'
state={'selected':selected,'next_qa_number':55,'sampling_seed':2026120154}
(out/'candidate_queues_DO_NOT_OPEN.json').write_text(json.dumps(queues,indent=2),encoding='utf-8')
(out/'selection_state_DO_NOT_OPEN.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
qa=[]
for r in selected:
    text=str(raw[r['num']]['text']).strip()
    qa.append({k:r[k] for k in ['qa_id','bank','date','speaker','word_count','character_count']}|{'head':text[:500],'tail':text[-700:],'max_page_marker':max([int(x) for x in re.findall(r'(?<![\d.])\b(\d{1,2})\b(?![\d.])',text)] or [0])})
(out/'quality_screening_queue.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
(out/'quality_decisions.json').write_text('[]',encoding='utf-8')
metadata={'sampling_seed':2026120154,'counts':dict(counts),'benchmark_union_n':len(benchmark),'pilot_exclusion_n':len(pilotids),'eligible_total':len(eligible),'strata':strata,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in src.iterdir() if p.suffix in ['.csv','.xlsx']},'frozen_before_ratings':True}
(out/'sampling_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stage':'Protocol and initial draw before rating','sha256':{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ['protocol_v2.md','select_larger_sample.py','selection_state_DO_NOT_OPEN.json','candidate_queues_DO_NOT_OPEN.json','sampling_metadata.json']}}
(out/'initial_draw_lock.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps({'counts':dict(counts),'benchmark_union_n':len(benchmark),'eligible_total':len(eligible),'selected_n':len(selected),'strata':strata},indent=2))
