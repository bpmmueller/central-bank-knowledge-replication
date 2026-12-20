"""Check one or more returned rating CSVs without opening the index key.
Usage: python -X utf8 check_returned_ratings.py LARGER_ROOT --rater Claude --out CHECK_DIR CSV...
Preserve original AI responses separately. This command never changes ratings.
"""
from pathlib import Path
import argparse,json,csv,re,hashlib,collections,shutil
def ws(s):return ' '.join(str(s).split())
def main():
 a=argparse.ArgumentParser();a.add_argument('root',type=Path);a.add_argument('--rater',required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('csv_files',nargs='+',type=Path);x=a.parse_args()
 text=json.loads((x.root/'Coordinator_DO_NOT_UPLOAD'/'blind_texts.json').read_text(encoding='utf-8'))
 byid={r['blind_id']:r['paragraphs'] for r in text};issues=[];warnings=[];quotechecks=[];rows=[];inputs=[]
 assert not x.out.exists(),'Choose a new check directory to preserve previous runs.'
 for p in x.csv_files:
  assert p.is_file(),p
  content=p.read_bytes();inputs.append(dict(path=str(p),sha256=hashlib.sha256(content).hexdigest()))
  with p.open(encoding='utf-8-sig',newline='') as f:
   reader=csv.DictReader(f)
   required=['blind_id','epistemic_acknowledgment_0_3','asserted_certainty_0_3','evidence_paragraphs','counterevidence','notes','source_quality','source_concerns','read_complete','last_paragraph_read']
   missing=set(required)-set(reader.fieldnames or [])
   if missing:issues.append(dict(file=p.name,error='missing columns',columns=sorted(missing)));continue
   for row in reader:
    sid=row.get('blind_id','').strip();row['blind_id']=sid;rows.append(row)
    if sid not in byid:issues.append(dict(id=sid,error='unknown ID'));continue
    ps=byid[sid]
    if row['read_complete'].strip().lower()!='yes':issues.append(dict(id=sid,error='full supplied reading not confirmed'))
    if row['last_paragraph_read'].strip()!=list(ps)[-1]:issues.append(dict(id=sid,error='last paragraph locator mismatch'))
    if row['source_quality'].strip().lower() not in ['ok','concern','unassessable']:issues.append(dict(id=sid,error='invalid source_quality'))
    if row['source_quality'].strip().lower()!='ok':warnings.append(dict(id=sid,warning='source concern',detail=row.get('source_concerns','')))
    scores={}
    for dim,col in [('A','epistemic_acknowledgment_0_3'),('B','asserted_certainty_0_3')]:
     v=row[col].strip()
     if v not in ['0','1','2','3']:issues.append(dict(id=sid,dimension=dim,error='score missing or outside 0-3'))
     else:scores[dim]=int(v)
    evidence=[]
    for field in ['evidence_paragraphs','counterevidence']:
     try:
      arr=json.loads(row[field])
      if not isinstance(arr,list):raise ValueError('not array')
     except (json.JSONDecodeError,ValueError,TypeError):
      issues.append(dict(id=sid,error='invalid JSON evidence array',column=field));continue
     for e in arr:
      if not isinstance(e,dict) or not all(k in e for k in ['dimension','paragraph','quote']):
       issues.append(dict(id=sid,error='malformed evidence object',column=field));continue
      dim=e['dimension'];loc=e['paragraph'];quote=e['quote']
      valid=dim in ['A','B'] and loc in ps and bool(ws(quote)) and ws(quote) in ws(ps.get(loc,''))
      quotechecks.append(dict(id=sid,column=field,dimension=dim,paragraph=loc,verified=valid))
      if not valid:issues.append(dict(id=sid,error='quote/locator mismatch',column=field,paragraph=loc))
      if field=='evidence_paragraphs' and valid:evidence.append(dim)
    for dim,v in scores.items():
     if v>0 and dim not in evidence:issues.append(dict(id=sid,dimension=dim,error='nonzero score lacks verified evidence'))
    if not row['notes'].strip():issues.append(dict(id=sid,error='missing explanation'))
    if not row.get('model_id','').strip() or row.get('model_id','').strip().lower()=='not recorded':warnings.append(dict(id=sid,warning='model provenance needs interface record'))
 counts=collections.Counter(r['blind_id'] for r in rows)
 for sid,n in counts.items():
  if n>1:issues.append(dict(id=sid,error='duplicate ratings',count=n))
 missing=sorted(set(byid)-set(counts))
 report={'rater_label':x.rater,'input_files':inputs,'rows':len(rows),'unique_ids':len(counts),'valid_for_supplied_subset':not issues,'complete_54':not missing and len(rows)==54 and not issues,'unsubmitted_ids':missing,'issues':issues,'warnings':warnings,'quotation_checks':quotechecks,'scores_or_key_modified':False}
 x.out.mkdir(parents=True)
 (x.out/'validation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 raw=x.out/'original_csv_copies';raw.mkdir()
 for i,p in enumerate(x.csv_files,1):shutil.copy2(p,raw/(f'{i:02}_'+p.name))
 if not issues:
  fields=list(dict.fromkeys(k for row in rows for k in row))
  with (x.out/'checked_ratings.csv').open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(sorted(rows,key=lambda r:r['blind_id']))
 print(json.dumps({k:report[k] for k in ['rows','unique_ids','valid_for_supplied_subset','complete_54']},indent=2))
 print(json.dumps({'issues':len(issues),'warnings':len(warnings),'quotes_checked':len(quotechecks)}))
 return 0 if not issues else 1
if __name__=='__main__':raise SystemExit(main())
