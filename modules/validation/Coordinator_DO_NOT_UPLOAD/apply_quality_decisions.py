from pathlib import Path
import sys,json,collections
from openpyxl import load_workbook
out,src=map(Path,sys.argv[1:3])
initial=json.loads((out/'selection_state_DO_NOT_OPEN.json').read_text())
queues=json.loads((out/'candidate_queues_DO_NOT_OPEN.json').read_text())
decisions=json.loads((out/'quality_decisions.json').read_text())
state=initial; selected=state['selected']; history=[]
for d in decisions:
    matches=[(i,r) for i,r in enumerate(selected) if r['qa_id']==d['qa_id']]
    assert len(matches)==1,d
    i,r=matches[0]
    if d['decision']=='reject':
        cell=r['cell']
        used={x['num'] for x in selected}|{x['excluded_num'] for x in history}
        pos,new=next((p,x) for p,x in enumerate(queues[cell]) if x['num'] not in used)
        rr=dict(new,qa_id=f"Q{state['next_qa_number']:03}",reserve_position=pos,status='pending_quality_review')
        state['next_qa_number']+=1
        history.append(dict(excluded_qa_id=r['qa_id'],excluded_num=r['num'],replacement_qa_id=rr['qa_id'],replacement_num=rr['num'],cell=cell,reason=d['reason'],source_url=d.get('source_url','')))
        selected[i]=rr
    else:
        assert d['decision'] in ['accept','accept_flagged']
        r['status']=d['decision'];r['quality_note']=d['reason'];r['source_url']=d.get('source_url','')
state['replacement_history']=history
(out/'screened_selection_DO_NOT_OPEN.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
assert len(selected)==54 and len(set(x['num'] for x in selected))==54
assert set(collections.Counter(x['cell'] for x in selected).values())=={3}
w=load_workbook(src/'Full consolidated speeches 20251221(1).xlsx',read_only=True,data_only=True)
it=w['Sheet1'].iter_rows(values_only=True);hdr=next(it);needed={r['num'] for r in selected}
raw={int(v[0]):dict(zip(hdr,v)) for v in it if v[0] is not None and int(v[0]) in needed};w.close()
qa=[]
for r in selected:
    if r['status']!='pending_quality_review':continue
    t=str(raw[r['num']]['text']).strip()
    qa.append({k:r[k] for k in ['qa_id','bank','date','speaker','word_count']}|{'head':t[:300],'tail':t[-650:]})
(out/'pending_quality_queue.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'selected':54,'replacements':len(history),'pending':len(qa)}))
print(json.dumps(qa,ensure_ascii=False,indent=2))
