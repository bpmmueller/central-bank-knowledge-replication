import os
for k in ["OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"]:
    os.environ[k]="1"
from pathlib import Path
import json, sys, hashlib, importlib.util
import numpy as np
import pandas as pd
B=Path(__file__).resolve().parent.parent
O=Path(__file__).resolve().parent
sys.path.insert(0,str(B/"selection"))
from student_t_utils import critical
d=pd.read_csv(B/"selection/analysis_input_full.csv")
d=d[d.retained_020.eq(1)].copy().reset_index(drop=True)
assert len(d)==1655 and d.speaker.nunique()==99
reference_year=2007
years=sorted(d.year.unique().astype(int).tolist())
yd=pd.get_dummies(d.year,dtype=float)
yd=yd.drop(columns=reference_year)
yd.columns=["year_"+str(y) for y in yd.columns]
Xraw=pd.concat([yd,d[["chair_at_speech","pre_meeting_7d","post_meeting_7d"]].astype(float)],axis=1)
W=Xraw-Xraw.groupby(d.speaker).transform("mean")
y=d.KL_base_to_row.to_numpy(float)
wy=(d.KL_base_to_row-d.groupby("speaker").KL_base_to_row.transform("mean")).to_numpy()
X=W.to_numpy(); n,p=X.shape; groups,labels=pd.factorize(d.speaker,sort=True); G=len(labels); K=G+p
assert np.linalg.matrix_rank(X)==p
b=np.linalg.lstsq(X,wy,rcond=None)[0]; e=wy-X@b
bread=np.linalg.inv(X.T@X)
scores=np.zeros((G,p)); np.add.at(scores,groups,X*e[:,None])
V=bread@(scores.T@scores)@bread*(G/(G-1))*((n-1)/(n-K))
se=np.sqrt(np.diag(V)); q=critical(G-1)
# Independent explicit-dummy fit and CR1 covariance check.
A=np.column_stack([pd.get_dummies(d.speaker,dtype=float).to_numpy(),Xraw.to_numpy()])
assert np.linalg.matrix_rank(A)==K
bb=np.linalg.lstsq(A,y,rcond=None)[0]; ee=y-A@bb
inv=np.linalg.pinv(A); br=inv@inv.T
S=np.zeros((G,K)); np.add.at(S,groups,A*ee[:,None])
VV=br@(S.T@S)@br*G/(G-1)*(n-1)/(n-K)
max_b=float(np.max(np.abs(bb[-p:]-b)))
max_se=float(np.max(np.abs(np.sqrt(np.diag(VV)[-p:])-se)))
assert max_b<1e-9 and max_se<1e-9
rows=[]
for year in years:
    part=d[d.year.eq(year)]
    row=dict(year=year,n=len(part),speakers=part.speaker.nunique(),reference=year==reference_year)
    if year==reference_year: row.update(estimate=0,se=None,ci_low=None,ci_high=None)
    else:
        j=list(Xraw.columns).index("year_"+str(year))
        row.update(estimate=float(b[j]),se=float(se[j]),ci_low=float(b[j]-q*se[j]),ci_high=float(b[j]+q*se[j]))
    rows.append(row)
pd.DataFrame(rows).to_csv(O/"Figure3_Year_Effects.csv",index=False)
year_result=dict(reference_year=reference_year,n=n,clusters=G,rank=K,df=G-1,years=rows,
    controls={name:dict(estimate=float(b[j]),se=float(se[j])) for j,name in enumerate(Xraw.columns) if not name.startswith("year_")},
    max_coefficient_check_difference=max_b,max_standard_error_check_difference=max_se)
(O/"Figure3_Verification.json").write_text(json.dumps(year_result,indent=2),encoding="utf-8")
orig=json.loads((B/"selection/regression_results.json").read_text())
models=[next(x for x in orig if x["scope"]==s and x["threshold"]==.2) for s in ["fed","ecb","boe","pooled"]]
names=["Fed","ECB","BoE","Pooled"]
table=["| | (1) Fed | (2) ECB | (3) BoE | (4) Pooled |","|---|---:|---:|---:|---:|"]
for term,label in [("post20080915","On or after 15 September 2008"),("chair_at_speech","Chair on speech date"),("pre_meeting_7d","Within 7 days before a policy meeting"),("post_meeting_7d","Within 7 days after a policy meeting")]:
    vals=[]
    for m in models:
        v=m["coefficients"].get(term)
        vals.append("Absorbed" if v is None else f'{v["estimate"]:.3f} ({v["se"]:.3f})')
    table.append("| "+label+" | "+" | ".join(vals)+" |")
table.append("| Post-cutoff 95% confidence interval | "+" | ".join(f'[{m["coefficients"]["post20080915"]["ci_low"]:.3f}, {m["coefficients"]["post20080915"]["ci_high"]:.3f}]' for m in models)+" |")
table.append("| Speaker fixed effects | Yes | Yes | Yes | Yes |")
for key,label,fmt in [("n","Speeches",",d"),("speakers","Speakers / clusters","d"),("crossers","Speakers observed before and after cutoff","d"),("r_squared","R-squared",".3f")]:
    table.append("| "+label+" | "+" | ".join(format(m[key],fmt) for m in models)+" |")
(O/"Table1_Corrected.md").write_text("\n".join(table)+"\n",encoding="utf-8")
summary=[]
for bank in ["fed","ecb","boe","pooled"]:
    g=d if bank=="pooled" else d[d.bank.eq(bank)]
    unique=g.drop_duplicates("speaker")
    assert (g.groupby("speaker")[["female","phdecon"]].nunique()<=1).all().all()
    summary.append(dict(bank=bank,n=len(g),speakers=g.speaker.nunique(),female_speakers=int(unique.female.sum()),
        phd_speakers=int(unique.phdecon.sum()),female_chairs=g.loc[g.female.eq(1)&g.chair_at_speech.eq(1),"speaker"].nunique(),
        female_chair_speeches=int((g.female.eq(1)&g.chair_at_speech.eq(1)).sum()),
        female_nonchair_speeches=int((g.female.eq(1)&g.chair_at_speech.eq(0)).sum()),
        female_speeches=int(g.female.sum()),chair_speeches=int(g.chair_at_speech.sum()),
        mean_kl=float(g.KL_base_to_row.mean()),sd_kl=float(g.KL_base_to_row.std()),min_kl=float(g.KL_base_to_row.min()),max_kl=float(g.KL_base_to_row.max()),
        first_date=int(g.date.min()),last_date=int(g.date.max())))
pd.DataFrame(summary).to_csv(O/"Estimation_Sample_Summary.csv",index=False)
(O/"Methods_Results_Numbers.json").write_text(json.dumps({"table1":models,"sample":summary,"figure3":year_result},indent=2),encoding="utf-8")
print(json.dumps({"sample":summary,"year_effects":rows,"table1":models,"matplotlib":bool(importlib.util.find_spec("matplotlib"))},indent=2))
