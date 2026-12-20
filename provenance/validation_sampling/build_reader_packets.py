"""Finalize the quality-screened sample without displaying its KL key.
Usage: python build_reader_packets.py SOURCE_DIR LARGER_ROOT
Run once. Initial selection, decisions, and original data remain unchanged.
"""
from pathlib import Path
import sys,json,csv,re,random,hashlib,html,zipfile,collections,datetime,platform
from openpyxl import load_workbook
src,root=map(Path,sys.argv[1:3]);coord=root/'Coordinator_DO_NOT_UPLOAD'
assert not (coord/'final_packet_lock.json').exists(),'Final packet already frozen; do not overwrite.'
state=json.loads((coord/'screened_selection_DO_NOT_OPEN.json').read_text())
selected=state['selected']
assert len(selected)==54 and all(r['status'] in ['accept','accept_flagged'] for r in selected)
assert set(collections.Counter(r['cell'] for r in selected).values())=={3}
rng=random.Random(2026120199);rng.shuffle(selected)
for i,r in enumerate(selected,1):r.update(blind_id=f'S{i:03}',batch=f'Batch_{(i-1)//9+1:02}')
w=load_workbook(src/'Full consolidated speeches 20251221(1).xlsx',read_only=True,data_only=True)
it=w['Sheet1'].iter_rows(values_only=True);hdr=next(it);needed={r['num'] for r in selected}
texts={int(v[0]):str(dict(zip(hdr,v))['text']).strip() for v in it if v[0] is not None and int(v[0]) in needed};w.close()
rubric=(root/'Rubric_v2.txt').read_text(encoding='utf-8')
prompt=(root/'Claude_Prompt.txt').read_text(encoding='utf-8')
cols=['blind_id','epistemic_acknowledgment_0_3','asserted_certainty_0_3','subject','genre','forecast_policy_claims','evidence_paragraphs','counterevidence','notes','source_quality','source_concerns','read_complete','last_paragraph_read','rater_id','model_id','assessment_date','assessment_run_id']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dumpcsv(p,rows,fields):
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=fields);wr.writeheader();wr.writerows(rows)
def paragraphs(t):
 # Reading blocks: preserve every original non-whitespace token, without correction.
 words=t.split();parts=[];j=0
 while j<len(words):
  end=min(j+200,len(words))
  while end<len(words) and end<j+260 and not re.search(r'[.!?][\x22\x27\u201d\u2019)]*$',words[end-1]):end+=1
  parts.append(' '.join(words[j:end]));j=end
 assert ' '.join(parts)==' '.join(t.split())
 return {f'P{i:03}':p for i,p in enumerate(parts,1)}
blind=[]
for r in selected:
 t=texts[r['num']]
 assert hashlib.sha256(t.encode()).hexdigest()==r['raw_text_sha256']
 ps=paragraphs(t)
 blind.append({'blind_id':r['blind_id'],'paragraphs':ps})
 r['last_paragraph']=list(ps)[-1]
def textdoc(records,title):
 sections=[title,'',rubric]
 for b in records:
  sections.append('\n'+'='*60+'\nSPEECH '+b['blind_id']+'\n'+'='*60)
  sections.extend(f'[{p}] {text}' for p,text in b['paragraphs'].items())
  sections.append('END OF SPEECH '+b['blind_id'])
 return '\n\n'.join(sections)+'\n'
def htmldoc(records,title):
 css='body{font:18px/1.65 Georgia,serif;max-width:950px;margin:40px auto;padding:0 24px;color:#202a35}h1,h2,nav{font-family:Arial,sans-serif}pre{white-space:pre-wrap;font:15px/1.6 Arial,sans-serif;background:#f1f4f7;padding:24px}small{color:#64748b;font:13px Arial,sans-serif;margin-right:10px}article{break-before:page;border-top:2px solid #cbd5e1;margin-top:50px;padding-top:18px}nav a{margin-right:16px} @media print{body{font-size:12pt;margin:0;max-width:none}nav{display:none}pre{font-size:10pt}}'
 out=['<!doctype html><html lang="en"><head><meta charset="utf-8"><title>'+html.escape(title)+'</title><style>'+css+'</style></head><body><h1>'+html.escape(title)+'</h1>']
 out.append('<nav>'+' '.join(f'<a href="#{b["blind_id"]}">{b["blind_id"]}</a>' for b in records)+'</nav>')
 out.append('<pre>'+html.escape(rubric)+'</pre>')
 for b in records:
  out.append('<article id="'+b['blind_id']+'"><h2>'+b['blind_id']+'</h2>')
  out.extend('<p><small>'+p+'</small>'+html.escape(t)+'</p>' for p,t in b['paragraphs'].items())
  out.append('<p><strong>END OF SPEECH '+b['blind_id']+'</strong></p></article>')
 return ''.join(out)+'</body></html>'
reader=root/'For_Claude';reader.mkdir()
(reader/'Claude_Prompt.txt').write_text(prompt,encoding='utf-8')
manifest=[]
for bi in range(6):
 records=blind[bi*9:(bi+1)*9];name=f'Batch_{bi+1:02}';folder=reader/name;folder.mkdir()
 (folder/(name+'_Speeches.txt')).write_text(textdoc(records,name+' - independent speech assessment'),encoding='utf-8')
 dumpcsv(folder/'ratings_blank.csv',[dict(blind_id=r['blind_id']) for r in records],cols)
 (folder/'Claude_Prompt.txt').write_text(prompt.replace('XX',f'{bi+1:02}'),encoding='utf-8')
 for b in records:manifest.append(dict(batch=name,blind_id=b['blind_id'],last_paragraph=list(b['paragraphs'])[-1],word_count=sum(len(t.split()) for t in b['paragraphs'].values())))
dumpcsv(reader/'batch_inventory.csv',manifest,list(manifest[0]))
allreader=root/'Blinded_Reader_Packet';allreader.mkdir()
(allreader/'speeches.html').write_text(htmldoc(blind,'Blinded reader packet - 54 speeches'),encoding='utf-8')
(allreader/'speeches.txt').write_text(textdoc(blind,'Blinded reader packet - 54 speeches'),encoding='utf-8')
dumpcsv(allreader/'ratings_blank.csv',[dict(blind_id=r['blind_id']) for r in blind],cols)
(allreader/'Rubric_v2.txt').write_text(rubric,encoding='utf-8')
(coord/'blind_texts.json').write_text(json.dumps(blind,ensure_ascii=False,indent=2),encoding='utf-8')
(coord/'score_key_DO_NOT_OPEN_UNTIL_RATINGS_LOCKED.json').write_text(json.dumps(selected,indent=2),encoding='utf-8')
dumpcsv(coord/'score_key_DO_NOT_OPEN_UNTIL_RATINGS_LOCKED.csv',selected,list(selected[0]))
# Independent random author-audit selection: one per bank-period.
arng=random.Random(2026120106);audit=[]
for bank in ['fed','ecb','boe']:
 for post in [0,1]:
  eligible=sorted((r for r in selected if r['bank']==bank and r['post20080915']==post),key=lambda x:x['num'])
  audit.append(arng.choice(eligible)['blind_id'])
arng.shuffle(audit)
auditrecords=[next(b for b in blind if b['blind_id']==x) for x in audit]
author=root/'Author_Audit_6';author.mkdir()
(author/'Author_Audit_6.html').write_text(htmldoc(auditrecords,'Optional blind author audit - six speeches'),encoding='utf-8')
(author/'Author_Audit_6.txt').write_text(textdoc(auditrecords,'Optional blind author audit - six speeches'),encoding='utf-8')
dumpcsv(author/'author_ratings_blank.csv',[dict(blind_id=x,rater_id='author') for x in audit],cols)
(author/'READ_FIRST.txt').write_text('Optional author audit\n\nRead these six texts before seeing AI scores or the hidden index key. Use the same rubric and record your first judgments. A short explanation and a located quotation for each dimension are sufficient; a spreadsheet or separate notes are both acceptable. No need to fill model-specific columns. This is an author audit, not independent outside-human validation. AI coding can proceed while you do this, provided you do not inspect its answers first. Keep any later reconsideration separate from the original ratings.\n',encoding='utf-8')
(coord/'author_audit_ids.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
quality=json.loads((coord/'quality_decisions.json').read_text())
rejected=[d for d in quality if d['decision']=='reject']
initial=json.loads((coord/'selection_state_DO_NOT_OPEN.json').read_text())['selected']
initial_rej=[r for r in initial if any(d['qa_id']==r['qa_id'] for d in rejected)]
qa_summary={
 'selected_n':54,'banks':dict(collections.Counter(r['bank'] for r in selected)),
 'bank_period_counts':dict(collections.Counter(r['bank']+'_'+str(r['post20080915']) for r in selected)),
 'cells':dict(collections.Counter(r['cell'] for r in selected)),
 'candidates_screened':54+len(rejected),'confirmed_substantive_truncations_replaced':len(rejected),
 'initial_draw_truncations':len(initial_rej),'initial_boe_n':18,
 'all_final_boe_endings_checked':True,'additional_ecb_official_checks':2,
 'selected_flagged':sum(r['status']=='accept_flagged' for r in selected),
 'word_count':sum(r['word_count'] for r in selected),
 'min_words':min(r['word_count'] for r in selected),'max_words':max(r['word_count'] for r in selected),
 'batches':6,'speeches_per_batch':9,'author_audit_n':6,
 'ratings_completed':0,'runtime':platform.python_version()
}
(coord/'quality_summary.json').write_text(json.dumps(qa_summary,indent=2),encoding='utf-8')
# Each ZIP contains only material intended for that reader.
for name,folder in [('For_Claude_54.zip',reader),('Author_Audit_6.zip',author)]:
 with zipfile.ZipFile(root/name,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(folder.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(folder))
 with zipfile.ZipFile(root/name) as z:
  assert not any(any(bad in n.lower() for bad in ['score_key','coordinator','selection','quality_decisions']) for n in z.namelist())
assert len(set(b['blind_id'] for b in blind))==54
assert len(audit)==len(set(audit))==6
# All packet content and selection/rubric evidence locked before any new ratings.
files=[p for folder in [reader,allreader,author] for p in folder.rglob('*') if p.is_file()]
files += [root/'Rubric_v2.txt',root/'Claude_Prompt.txt',root/'For_Claude_54.zip',root/'Author_Audit_6.zip']
files += [coord/x for x in ['protocol_v2.md','select_larger_sample.py','apply_quality_decisions.py','build_reader_packets.py','quality_decisions.json','screened_selection_DO_NOT_OPEN.json','score_key_DO_NOT_OPEN_UNTIL_RATINGS_LOCKED.json','blind_texts.json','author_audit_ids.json']]
receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stage':'Final selection and reader packets frozen before new ratings','sha256':{str(p.relative_to(root)).replace('\\','/'):sha(p) for p in files}}
(coord/'final_packet_lock.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(qa_summary,indent=2))
