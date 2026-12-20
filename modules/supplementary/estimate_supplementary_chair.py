"""Compare old and contemporaneous chair in supplementary specifications.
Run python -X utf8 estimate_supplementary_chair.py
Sample and all controls are fixed; only the chair definition changes.
"""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import pandas as pd
from student_t_utils import tp,critical
root=Path(__file__).resolve().parent
d=pd.read_csv(root/'chair_at_speech_sample.csv')
assert len(d)==1655 and d.num.is_unique and d.speaker.nunique()==99
def fit(part,label,chair):
    part=part.reset_index(drop=True)
    names=['phdecon','female',chair,'pre_meeting_7d','post_meeting_7d']
    X=pd.concat([pd.DataFrame({'constant':np.ones(len(part))}),part[names].astype(float),
       pd.get_dummies(part.bank,prefix='bank',drop_first=True,dtype=float),
       pd.get_dummies(part.date//10000,prefix='year',drop_first=True,dtype=float)],axis=1)
    a=X.to_numpy();y=part.KL_base_to_row.to_numpy();n=len(part)
    b,_,rank,_=np.linalg.lstsq(a,y,rcond=None)
    assert rank==a.shape[1],label
    e=y-a@b;g=part.speaker.nunique()
    inv=np.linalg.pinv(a);bread=inv@inv.T
    scores=pd.DataFrame(a*e[:,None]).groupby(part.speaker).sum().to_numpy()
    V=bread@(scores.T@scores)@bread*(g/(g-1))*((n-1)/(n-rank))
    se=np.sqrt(np.maximum(0,np.diag(V)));c=critical(g-1)
    r={'model':label,'chair_variable':chair,'n':n,'speaker_clusters':g,'rank':int(rank),'r2':float(1-e@e/((y-y.mean())@(y-y.mean()))),'coefficients':{}}
    for term in names:
        i=X.columns.get_loc(term)
        r['coefficients'][term]={'b':float(b[i]),'se':float(se[i]),'p':float(tp(b[i]/se[i],g-1)),'ci_low':float(b[i]-c*se[i]),'ci_high':float(b[i]+c*se[i])}
    # Independently partial out bank/year effects before estimating substantive coefficients.
    Z=X.drop(columns=names).to_numpy()
    Q,_=np.linalg.qr(Z,mode='reduced')
    W=part[names].to_numpy(dtype=float)
    wb=np.linalg.lstsq(W-Q@(Q.T@W),y-Q@(Q.T@y),rcond=None)[0]
    assert np.max(np.abs(wb-np.array([r['coefficients'][k]['b'] for k in names])))<1e-10
    return r
models=[]
for label,part in [('pooled',d),('fed',d[d.bank=='fed']),('ecb',d[d.bank=='ecb']),('boe',d[d.bank=='boe'])]:
    for chair in ['chair','chair_at_speech']:models.append(fit(part,label,chair))
models.append(fit(d[d.emi_predecessor==0],'pooled_exclude_EMI','chair_at_speech'))
old=models[0]['coefficients']
for name,value in {'phdecon':-.27331130550873506,'female':.024633973637611224,'chair':-.11979290079500196}.items():
    assert abs(old[name]['b']-value)<1e-10
assert abs(old['chair']['se']-.1190506095822635)<1e-10
assert abs(old['chair']['p']-.31678055766007285)<1e-10
rows=[]
for m in models:
    for term,v in m['coefficients'].items():
        rows.append(dict(model=m['model'],chair_variable=m['chair_variable'],n=m['n'],speaker_clusters=m['speaker_clusters'],term=term,**v))
pd.DataFrame(rows).to_csv(root/'supplementary_chair_results.csv',index=False)
result={'sample':'Frozen historical 1655-speech estimation sample','outcome':'KL distance from uncertainty-oriented benchmark','specification':'Economics PhD, female, chair variable, pre/post meeting 7-day indicators, bank and calendar-year effects; no speaker fixed effects','uncertainty':'Speaker-clustered CR1 covariance and t(G-1) intervals/p-values','models':models,'checks':{'old_pooled_coefficients_and_chair_inference_reproduced':True,'full_rank_all_models':True,'partialling_out_matches_all_coefficients':True},'sample_sha256':hashlib.sha256((root/'chair_at_speech_sample.csv').read_bytes()).hexdigest(),'python':sys.version,'numpy':np.__version__,'pandas':pd.__version__}
(root/'supplementary_chair_results.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps({'pooled':models[:2],'by_bank_new':[m for m in models if m['model'] in ['fed','ecb','boe'] and m['chair_variable']=='chair_at_speech'],'exclude_EMI':models[-1],'checks':result['checks']},indent=2))
