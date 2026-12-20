"""Policy-content selection audit. Run: python -X utf8 analyze_selection.py
Numpy and pandas only. All thresholds are specified before results are examined.
Input is a complete parsed-text snapshot of the uploaded CSV, not byte-identical raw transfer.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
os.environ.setdefault("OMP_NUM_THREADS","1")
from pathlib import Path
import json,hashlib,re,unicodedata,platform
import numpy as np
import pandas as pd
from student_t_utils import tp,critical
ROOT=Path(__file__).resolve().parent
Y="KL_base_to_row"; SCORE="core_cb_index_tfidf"; POST="post20080915"
THRESHOLDS=[0,.10,.15,.20,.25,.30]
COV=[POST,"chair_at_speech","pre_meeting_7d","post_meeting_7d"]
def write(name,text): (ROOT/name).write_text(text,encoding="utf-8")
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
raw=pd.read_csv(ROOT/"source_read_snapshot.csv",na_values=["."])
blank=raw[raw["num"].isna()]
assert len(blank)==1 and blank.drop(columns=["num"]).isna().all().all()
valid=raw[raw["num"].notna()].copy()
assert len(valid)==4977 and valid.num.is_unique
d=valid[valid.bank.isin(["fed","ecb","boe"])].copy().reset_index(drop=True)
assert len(d)==4946
required=[Y,SCORE,POST,"date","speaker","phdecon","female","chair","pre_meeting_7d","post_meeting_7d"]
assert d[required].notna().all().all()
for c in ["num","date","year","id","type",POST,"phdecon","female","chair","pre_meeting_7d","post_meeting_7d"]:
    d[c]=d[c].astype(int)
dates=pd.to_datetime(d.date.astype(str),format="%Y%m%d",errors="raise")
assert (dates.dt.year.to_numpy()==d.year.to_numpy()).all()
assert (d[POST]==(d.date>=20080915).astype(int)).all()
assert (d.groupby("speaker").bank.nunique()==1).all()
src=json.loads((ROOT/"tenure_sources.json").read_text())
tenures=pd.DataFrame(src["rows"],columns=src["columns"])
assert d.date.between(src["coverage_start"],src["coverage_end"]).all()
def norm(s): return re.sub("[^a-z0-9]","",unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower())
def classify(bank,name,date):
    matches=[r for r in tenures.to_dict("records") if r["bank"]==bank and any(norm(r["speaker"])==norm(person) for person in name.split(",")) and r["start_yyyymmdd"]<=date<=r["end_yyyymmdd"]]
    assert len(matches)<=1
    return int(bool(matches))
d["chair_at_speech"]=[classify(r.bank,r.speaker,r.date) for r in d.itertuples()]
d["emi_predecessor"]=((d.bank=="ecb")&(d.date<19980601)).astype(int)
d["joint_speech"]=d.speaker.str.contains(",",regex=False).astype(int)
d["retained_020"]=(d[SCORE]>=.20).astype(int)
d["period"]=np.where(d[POST].eq(1),"post","pre")
# The baseline sample must be exactly the approved frozen analysis.
frozen=pd.read_csv(ROOT/"frozen_1655_with_chair.csv").sort_values("num").reset_index(drop=True)
baseline=d[d.retained_020.eq(1)].sort_values("num").reset_index(drop=True)
assert len(baseline)==1655
for c in ["num","bank","speaker","date",Y,SCORE,POST,"phdecon","female","chair"]+COV[1:]:
    pd.testing.assert_series_equal(baseline[c],frozen[c],check_dtype=False,check_names=False)
assert baseline.groupby("bank").size().to_dict()=={"boe":370,"ecb":785,"fed":500}
d.to_csv(ROOT/"analysis_input_full.csv",index=False)
d.to_stata(ROOT/"analysis_input_full.dta",write_index=False,version=118)
pd.testing.assert_frame_equal(d,pd.read_stata(ROOT/"analysis_input_full.dta",convert_categoricals=False),check_dtype=False)
oldcols=["num","bank","speaker","date","chair","chair_at_speech"]
d[d.chair.ne(d.chair_at_speech)][oldcols].to_csv(ROOT/"chair_reclassifications_full.csv",index=False)
checks=[]
models=[]
def fit(label,part,threshold,scope):
    part=part.reset_index(drop=True); n=len(part)
    groups=part.speaker
    codes,unique=pd.factorize(groups,sort=True); G=len(unique)
    y=part[Y].to_numpy(float)
    wy=(part[Y]-part.groupby("speaker")[Y].transform("mean")).to_numpy(float)
    W=(part[COV]-part.groupby("speaker")[COV].transform("mean")).to_numpy(float)
    keep=[]; omitted=[]
    for j,c in enumerate(COV):
        test=W[:,keep+[j]]
        if np.linalg.matrix_rank(test)>len(keep): keep.append(j)
        else: omitted.append(c)
    assert 0 in keep,(label,"post not identified")
    X=W[:,keep]; p=len(keep); K=G+p
    assert n>K and G>1
    b=np.linalg.lstsq(X,wy,rcond=None)[0]; e=wy-X@b
    bread=np.linalg.inv(X.T@X)
    scores=np.zeros((G,p)); np.add.at(scores,codes,X*e[:,None])
    V=bread@(scores.T@scores)@bread*G/(G-1)*(n-1)/(n-K)
    assert np.diag(V).min()>-1e-10
    se=np.sqrt(np.maximum(np.diag(V),0)); q=critical(G-1)
    cross=int((part.groupby("speaker")[POST].nunique()==2).sum())
    coefficients={}
    for j,k in enumerate(keep):
        coefficients[COV[k]]=dict(estimate=float(b[j]),se=float(se[j]),
            p=float(tp(b[j]/se[j],G-1)),ci_low=float(b[j]-q*se[j]),ci_high=float(b[j]+q*se[j]))
    m=dict(model=label,threshold=threshold,scope=scope,n=n,speakers=G,crossers=cross,
        rank=K,df=G-1,n_pre=int(part[POST].eq(0).sum()),n_post=int(part[POST].eq(1).sum()),
        r_squared=float(1-e@e/((y-y.mean())@(y-y.mean()))),omitted=omitted,coefficients=coefficients)
    models.append(m)
    # Check normal equations for all fitted within transformations.
    assert float(np.max(np.abs(X.T@e)))<1e-7
    checks.append(dict(model=label,within_rank=p,full_rank=K,normal_equation_error=float(np.max(np.abs(X.T@e)))))
    return m

def subset(frame,t): return frame if t==0 else frame[frame[SCORE]>=t]
for t in THRESHOLDS:
    part=subset(d,t)
    fit("pooled_"+str(t),part,t,"pooled")
    for bank in ["fed","ecb","boe"]:
        fit(bank+"_"+str(t),part[part.bank==bank],t,bank)
basecross=baseline.groupby("speaker")[POST].nunique()
fixed_names=set(basecross[basecross.eq(2)].index)
assert len(fixed_names)==17
for t in THRESHOLDS:
    fit("original17_"+str(t),subset(d[d.speaker.isin(fixed_names)],t),t,"original17")

def get(scope,t): return next(m for m in models if m["scope"]==scope and m["threshold"]==t)
assert abs(get("pooled",.2)["coefficients"][POST]["estimate"]-.7267920736033258)<1e-9
assert abs(get("original17",.2)["coefficients"][POST]["estimate"]-.7049465789496316)<1e-9

# Independent explicit dummy-model check on the no-filter pooled specification.
part=d.reset_index(drop=True)
A=pd.concat([pd.DataFrame({"constant":np.ones(len(part))}),part[COV].astype(float),
    pd.get_dummies(part.speaker,drop_first=True,dtype=float)],axis=1).to_numpy()
yy=part[Y].to_numpy(float); bb=np.linalg.lstsq(A,yy,rcond=None)[0]
assert np.linalg.matrix_rank(A)==A.shape[1]
inv=np.linalg.pinv(A); br=inv@inv.T; ee=yy-A@bb
codes,unique=pd.factorize(part.speaker,sort=True); G=len(unique); N=len(part); K=A.shape[1]
scores=np.zeros((G,K));np.add.at(scores,codes,A*ee[:,None])
VV=br@(scores.T@scores)@br*G/(G-1)*(N-1)/(N-K)
unfiltered=get("pooled",0)
for j,c in enumerate(COV,1):
    assert abs(bb[j]-unfiltered["coefficients"][c]["estimate"])<1e-9
    assert abs(np.sqrt(VV[j,j])-unfiltered["coefficients"][c]["se"])<1e-9

rows=[]
for m in models:
    for term,v in m["coefficients"].items():
        rows.append({k:m[k] for k in ["model","threshold","scope","n","speakers","crossers","rank","df","n_pre","n_post","r_squared"]}|dict(term=term,**v))
results=pd.DataFrame(rows)
results.to_csv(ROOT/"regression_results.csv",index=False)
write("regression_results.json",json.dumps(models,indent=2))

counts=[]
for bank,g in d.groupby("bank"):
    for t in THRESHOLDS:
        z=subset(g,t)
        counts.append(dict(bank=bank,threshold=t,available=len(g),retained=len(z),
            excluded=len(g)-len(z),retention_rate=len(z)/len(g),speakers=z.speaker.nunique()))
pd.DataFrame(counts).to_csv(ROOT/"retention_by_bank_threshold.csv",index=False)
def retention(keys,name):
    rows=[]
    for group,g in d.groupby(keys):
        group=group if isinstance(group,tuple) else (group,)
        rows.append(dict(zip(keys,group))|dict(available=len(g),retained=int(g.retained_020.sum()),
            excluded=int((1-g.retained_020).sum()),retention_rate=float(g.retained_020.mean())))
    out=pd.DataFrame(rows);out.to_csv(ROOT/name,index=False);return out
byyear=retention(["bank","year"],"retention_by_bank_year.csv")
byperiod=retention(["bank","period"],"retention_by_bank_period.csv")
byspeaker=retention(["bank","speaker","period"],"retention_by_speaker_period.csv")
desc=[]
for bank in ["pooled","fed","ecb","boe"]:
    group=d if bank=="pooled" else d[d.bank==bank]
    for status,g in [("all",group),("retained",group[group.retained_020.eq(1)]),("excluded",group[group.retained_020.eq(0)])]:
        for var in [Y,SCORE,"year","female","phdecon","chair_at_speech","pre_meeting_7d","post_meeting_7d"]:
            desc.append(dict(bank=bank,sample=status,variable=var,n=len(g),
                speakers=g.speaker.nunique(),mean=float(g[var].mean()),sd=float(g[var].std()),
                minimum=float(g[var].min()),maximum=float(g[var].max())))
pd.DataFrame(desc).to_csv(ROOT/"descriptive_statistics.csv",index=False)
# These are speech shares; distinct-speaker counts are separate to avoid conflation.
composition=[]
for bank in ["pooled","fed","ecb","boe"]:
    group=d if bank=="pooled" else d[d.bank==bank]
    for status,g in [("all",group),("retained",group[group.retained_020.eq(1)]),("excluded",group[group.retained_020.eq(0)])]:
        composition.append(dict(bank=bank,sample=status,n=len(g),speakers=g.speaker.nunique(),
            female_speeches=int(g.female.sum()),female_speakers=g.loc[g.female.eq(1),"speaker"].nunique(),
            phd_speeches=int(g.phdecon.sum()),phd_speakers=g.loc[g.phdecon.eq(1),"speaker"].nunique(),
            chair_speeches=int(g.chair_at_speech.sum()),chair_speakers=g.loc[g.chair_at_speech.eq(1),"speaker"].nunique(),
            crossers=int((g.groupby("speaker")[POST].nunique()==2).sum())))
pd.DataFrame(composition).to_csv(ROOT/"sample_composition.csv",index=False)
topics=["Topic_"+str(j) for j in range(1,21)]
assert d[topics].notna().all().all()
profile=d.groupby(["bank","period","retained_020"])[topics].mean().reset_index()
profile.to_csv(ROOT/"mean_topic_weights_by_selection.csv",index=False)
# Source counts are reported, not silently deduplicated or reconciled by dropping observations.
corpus=valid.groupby("bank").size().rename("rows").reset_index()
corpus.to_csv(ROOT/"corpus_counts.csv",index=False)
identity=d.groupby("speaker").agg(bank=("bank","first"),n=("num","size"),distinct_source_ids=("id","nunique"),
    first_date=("date","min"),last_date=("date","max")).reset_index()
identity.to_csv(ROOT/"speaker_inventory.csv",index=False)

headline=results[(results.scope=="pooled")&(results.term==POST)].sort_values("threshold")
md="# Policy-content selection: corrected regression comparison\n\n"
md+="All columns use speech-level KL distance, speaker fixed effects, contemporaneous chair status, "
md+="and the two meeting-proximity indicators. Standard errors are clustered by speaker (CR1); "
md+="intervals and tests use t(G-1). Calendar-year effects are not included in these broad before/after models.\n\n"
md+="| Policy-content cutoff | Speeches | Speaker units | Speakers observed pre/post | Post-cutoff coefficient | 95% CI |\n|---|---:|---:|---:|---:|---:|\n"
for r in headline.itertuples():
    label="No filter" if r.threshold==0 else f"{r.threshold:.2f}"
    md+=f"| {label} | {r.n:,} | {r.speakers} | {r.crossers} | {r.estimate:.3f} | [{r.ci_low:.3f}, {r.ci_high:.3f}] |\n"
md+="\nThe date cutoff is 15 September 2008 throughout. Thresholds refer to the stored "
md+="policy-content score, which is rounded to three decimals. Equality is included; "
md+="0.20 exactly reproduces the prior 1,655-speech sample. The full sample has 112 speaker labels, including one jointly authored speech treated as its own fixed-effect unit; 111 distinct source person IDs are present. No threshold was selected after "
md+="inspecting the results. These are descriptive period associations, not causal crisis effects "
md+="or measures of overconfidence. Dependence due to common time shocks is not addressed by speaker clustering.\n"
write("Selection_Regression_Table.md",md)
banktable="| Cutoff | Fed | ECB | BoE |\n|---|---:|---:|---:|\n"
for t in THRESHOLDS:
    cells=[]
    for bank in ["fed","ecb","boe"]:
        m=get(bank,t);v=m["coefficients"][POST]
        cells.append(f'{v["estimate"]:.3f} [{v["ci_low"]:.3f}, {v["ci_high"]:.3f}]')
    banktable+=f'| {"No filter" if t==0 else f"{t:.2f}"} | '+" | ".join(cells)+" |\n"
write("Bank_Regression_Comparison.md",
    "# Bank-specific selection sensitivity\n\nPost-cutoff coefficients and 95% confidence intervals. "
    "Specifications match the pooled models. Chair status is omitted when absorbed by speaker effects "
    "(including the ECB). Full coefficients, cluster counts and omitted regressors are in the JSON/CSV results.\n\n"+banktable)
write("verification.json",json.dumps(dict(date="2026-12-09",input_sha256=digest(ROOT/"source_read_snapshot.csv"),
    valid_rows=len(valid),three_bank_rows=len(d),blank_placeholder_rows=len(blank),baseline_rows=len(baseline),
    baseline_exact_match=True,python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,
    thresholds=THRESHOLDS,model_checks=checks,explicit_unfiltered_dummy_check=True,
    stata_executed=False,source_byte_identical=False,joint_speech_rows=int(d.joint_speech.sum()),distinct_source_person_ids=int(d.id.nunique())),indent=2))
print(md)
print("\nRetention before and after the date cutoff:\n"+byperiod.to_string(index=False))
print("\nBank-specific estimates:\n"+banktable)
print("\nOriginal-17-speaker checks:\n"+results[(results.scope=="original17")&(results.term==POST)][["threshold","n","speakers","crossers","estimate","se","p","ci_low","ci_high"]].to_string(index=False))
print("\nSample composition:\n"+pd.DataFrame(composition).to_string(index=False))
