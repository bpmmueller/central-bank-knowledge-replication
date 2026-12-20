"""Reproduce the prespecified larger-sample validation after both rating streams lock.
Usage: python -X utf8 analyze_validation.py LARGER_ROOT OUTPUT_DIR
Uses numpy/pandas. Does not alter original ratings, sampling, index, or protocol.
"""
from pathlib import Path
import sys,json,csv,hashlib,collections,datetime,math
import numpy as np
import pandas as pd
root,out=map(Path,sys.argv[1:3]);coord=root/'Coordinator_DO_NOT_UPLOAD'
assert (out/'second_ai_ratings_lock.json').exists(),'Second assessment must lock before unblinding.'
assert not (out/'validation_results.json').exists(),'Preserve first analysis; choose a new output directory.'
def readjson(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name,h in readjson(coord/'final_packet_lock.json')['sha256'].items():assert sha(root/name)==h,('packet changed',name)
for f in readjson(out/'claude_originals_receipt.json')['files']:assert sha(root/f['project_relative_copy'])==f['sha256']
for f in readjson(out/'second_ai_ratings_lock.json')['files']:assert sha(root/f['project_relative_path'])==f['sha256']
scores=['epistemic_acknowledgment_0_3','asserted_certainty_0_3']
def stream(paths,label):
 rows=[];schema=None
 for p in paths:
  with p.open(encoding='utf-8-sig',newline='') as f:
   rd=csv.DictReader(f)
   if schema is None:schema=rd.fieldnames
   assert all(k in rd.fieldnames for k in ['blind_id']+scores),p
   for r in rd:r['_input_file']=p.name;rows.append(r)
 df=pd.DataFrame(rows)
 assert len(df)==54 and df.blind_id.nunique()==54,(label,len(df))
 assert set(df.blind_id)=={f'S{i:03}' for i in range(1,55)}
 for col in scores:
  assert df[col].astype(str).str.fullmatch('[0-3]').all(),(label,col)
  df[col]=df[col].astype(int)
 assert df.read_complete.str.lower().eq('yes').all(),label
 df.to_csv(out/(label+'_ratings_merged.csv'),index=False,encoding='utf-8-sig')
 return df
claude=stream(sorted((root/'Returned_Ratings'/'Claude_Check_2026-12-04'/'original_csv_copies').glob('*.csv')),'Claude')
other=stream(sorted((root/'Second_AI_2026-12-04').glob('Batch_*/ratings_completed_batch_*.csv')),'ChatGPT')
key=pd.DataFrame(readjson(coord/'score_key_DO_NOT_OPEN_UNTIL_RATINGS_LOCKED.json'))
df=key[['blind_id','num','bank','date','speaker','post20080915','KL_base_to_row','band','word_count','dominant_topic','status','quality_note','source_url']].copy()
df['bank_period']=df.bank+'_'+df.post20080915.astype(str)
for label,ratings in [('Claude',claude),('ChatGPT',other)]:
 small=ratings[['blind_id']+scores+['source_quality','source_concerns','notes','subject','genre','model_id','assessment_date']]
 ren={scores[0]:label+'_A',scores[1]:label+'_B'}
 ren.update({c:label+'_'+c for c in small.columns if c not in ['blind_id']+scores})
 df=df.merge(small.rename(columns=ren),on='blind_id',validate='one_to_one')
df=df.sort_values('blind_id')
assert len(df)==54
df.to_csv(out/'ratings_joined_with_index.csv',index=False,encoding='utf-8-sig')
def pearson(x,y):
 x=np.asarray(x,dtype=float);y=np.asarray(y,dtype=float)
 if len(x)<3 or np.ptp(x)==0 or np.ptp(y)==0:return None
 return float(np.corrcoef(x,y)[0,1])
def rho(x,y):return pearson(pd.Series(np.asarray(x)).rank(method='average'),pd.Series(np.asarray(y)).rank(method='average'))
def assoc(part,col):
 return dict(n=len(part),rho=rho(part.KL_base_to_row,part[col]))
def grouped_rank_assoc(col):
 x=df.KL_base_to_row.rank(method='average');y=df[col].rank(method='average')
 x=x-x.groupby(df.bank_period).transform('mean');y=y-y.groupby(df.bank_period).transform('mean')
 return dict(n=len(df),rho=pearson(x,y))
def agreement(a,b):
 a=np.asarray(a,dtype=int);b=np.asarray(b,dtype=int);ct=np.zeros((4,4),dtype=int)
 for x,y in zip(a,b):ct[x,y]+=1
 observed=ct/len(a);expected=np.outer(ct.sum(axis=1),ct.sum(axis=0))/(len(a)**2)
 linear=np.abs(np.arange(4)[:,None]-np.arange(4)[None,:])/3
 binary=1-np.eye(4)
 def kap(w):
  denominator=float((w*expected).sum())
  return None if denominator==0 else float(1-(w*observed).sum()/denominator)
 return dict(n=len(a),exact_count=int((a==b).sum()),exact_fraction=float((a==b).mean()),within_one_count=int((abs(a-b)<=1).sum()),mean_absolute_difference=float(abs(a-b).mean()),kappa_unweighted=kap(binary),kappa_linear_weighted=kap(linear),spearman_between_raters=rho(a,b),contingency_rows_Claude_columns_ChatGPT=ct.tolist())
primary={};conditional={};within={};leaveout={};fixed_flags={};all_flags={};distributions={}
fixed_ok=df.status!='accept_flagged'
anyflag=(df.status=='accept_flagged')|(df.Claude_source_quality.str.lower()!='ok')|(df.ChatGPT_source_quality.str.lower()!='ok')
for label in ['Claude','ChatGPT']:
 for dim in ['A','B']:
  c=label+'_'+dim
  primary[c]=assoc(df,c);conditional[c]=grouped_rank_assoc(c)
  within[c]={g:assoc(p,c) for g,p in df.groupby('bank_period')}
  leaveout[c]={bank:assoc(df[df.bank!=bank],c) for bank in ['fed','ecb','boe']}
  fixed_flags[c]=assoc(df[fixed_ok],c)
  all_flags[c]=assoc(df[~anyflag],c)
  distributions[c]={str(i):int((df[c]==i).sum()) for i in range(4)}
agree={d:agreement(df['Claude_'+d],df['ChatGPT_'+d]) for d in ['A','B']}
diagnostics={}
for label in ['Claude','ChatGPT']:
 diagnostics[label]={'A_B_correlation':rho(df[label+'_A'],df[label+'_B']),
  'A_word_count_correlation':rho(df[label+'_A'],df.word_count),
  'B_word_count_correlation':rho(df[label+'_B'],df.word_count)}
# Describe terciles within original bank-period frame, without imposing thresholds.
band_summaries=[]
for label in ['Claude','ChatGPT']:
 for band in ['lower','middle','upper']:
  p=df[df.band==band]
  band_summaries.append(dict(rater=label,band=band,n=len(p),mean_A=float(p[label+'_A'].mean()),mean_B=float(p[label+'_B'].mean()),median_A=float(p[label+'_A'].median()),median_B=float(p[label+'_B'].median())))
pd.DataFrame(band_summaries).to_csv(out/'tercile_descriptions.csv',index=False)
df.assign(A_difference=df.Claude_A-df.ChatGPT_A,B_difference=df.Claude_B-df.ChatGPT_B).query('A_difference != 0 or B_difference != 0').to_csv(out/'rating_disagreements.csv',index=False,encoding='utf-8-sig')
quality={}
for label,path in [('Claude',root/'Returned_Ratings'/'Claude_Check_2026-12-04'/'validation_report.json'),('ChatGPT',root/'Returned_Ratings'/'ChatGPT_Check_2026-12-04'/'validation_report.json')]:
 r=readjson(path)
 quality[label]=dict(rows=r['rows'],unique_ids=r['unique_ids'],quotes_checked=len(r['quotation_checks']),quotes_verified=sum(x['verified'] for x in r['quotation_checks']),issues=r['issues'],warning_types=dict(collections.Counter(w['warning'] for w in r['warnings'])))
results=dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),n=54,primary_spearman=primary,bank_period_adjusted_global_rank_correlations=conditional,within_bank_period=within,leave_one_bank_out=leaveout,exclude_fixed_source_flags=fixed_flags,exclude_all_rater_or_fixed_source_concerns=all_flags,any_source_flag_n=int(anyflag.sum()),fixed_source_flag_n=int((~fixed_ok).sum()),agreement=agree,score_distributions=distributions,tercile_descriptions=band_summaries,secondary_descriptive_diagnostics=diagnostics,quality=quality,inference='Descriptive statistics for a purposively balanced probability draw within the eligible frame. No corpus-prevalence claim, no causal inference, no pass/fail p-value threshold.',new_rater_protocol='Two AI rating streams. Second stream uses six isolated same-system agents, one assigned batch each, without exposure to Claude scores or index. Not six ratings per speech. No human audit included.')
(out/'validation_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
# Compact table for the author. Full secondary outputs remain in JSON.
rows=[]
for label in ['Claude','ChatGPT']:
 for dim in ['A','B']:
  c=label+'_'+dim
  rows.append(dict(rater=label,dimension='Epistemic acknowledgment' if dim=='A' else 'Asserted certainty',n=54,rho=primary[c]['rho'],bank_period_adjusted_rho=conditional[c]['rho'],rho_excluding_fixed_flags=fixed_flags[c]['rho']))
pd.DataFrame(rows).to_csv(out/'validation_summary.csv',index=False)
receipt={'utc':results['created_utc'],'inputs':{'protocol':sha(coord/'protocol_v2.md'),'script':sha(Path(__file__)),'claude_receipt':sha(out/'claude_originals_receipt.json'),'second_ai_lock':sha(out/'second_ai_ratings_lock.json'),'packet_lock':sha(coord/'final_packet_lock.json')},'outputs':{p.name:sha(p) for p in out.iterdir() if p.is_file() and p.suffix in ['.json','.csv']}}
(out/'analysis_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps({k:results[k] for k in ['n','primary_spearman','bank_period_adjusted_global_rank_correlations','agreement','score_distributions','exclude_fixed_source_flags','exclude_all_rater_or_fixed_source_concerns','tercile_descriptions']},indent=2))
