"""Compare the saved and reconstructed KL in the previously corrected regressions.
This is a comparison of one reconstructed model, not the topic-count/seed sensitivity grid.
"""
import os
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[key]="1"
from pathlib import Path
import argparse, json
import numpy as np
import pandas as pd
from scipy.stats import t

ROOT=Path(__file__).resolve().parent
POST="post20080915"
CONTROLS=[POST,"chair_at_speech","pre_meeting_7d","post_meeting_7d"]

def fit(part, outcome, controls):
    part=part.reset_index(drop=True)
    codes, names=pd.factorize(part["speaker"],sort=True)
    n=len(part); g=len(names)
    y=part[outcome].to_numpy(float)
    wy=(part[outcome]-part.groupby("speaker")[outcome].transform("mean")).to_numpy(float)
    w=(part[controls]-part.groupby("speaker")[controls].transform("mean")).to_numpy(float)
    keep=[]; omitted=[]
    for j,c in enumerate(controls):
        if np.linalg.matrix_rank(w[:,keep+[j]])>len(keep): keep.append(j)
        else: omitted.append(c)
    assert 0 in keep
    x=w[:,keep]; k=g+len(keep)
    b=np.linalg.lstsq(x,wy,rcond=None)[0]; e=wy-x@b
    bread=np.linalg.inv(x.T@x)
    scores=np.zeros((g,len(keep))); np.add.at(scores,codes,x*e[:,None])
    v=bread@(scores.T@scores)@bread*g/(g-1)*(n-1)/(n-k)
    se=np.sqrt(np.diag(v))
    q=t.ppf(.975,g-1)
    assert np.max(np.abs(x.T@e))<1e-7
    result={"n":n,"speakers":g,"crossers":int(part.groupby("speaker")[POST].nunique().eq(2).sum()),
        "rank":k,"df":g-1,"omitted":omitted,"coefficients":{}}
    for j,index in enumerate(keep):
        result["coefficients"][controls[index]]={
            "estimate":float(b[j]),"se":float(se[j]),"p":float(2*t.sf(abs(b[j]/se[j]),g-1)),
            "ci_low":float(b[j]-q*se[j]),"ci_high":float(b[j]+q*se[j])}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/"results_2026-12-17")
    args=parser.parse_args()
    out=args.output
    d=pd.read_csv(ROOT/"regression_reference.csv")
    scores=pd.read_csv(out/"kl_score_comparison.csv")
    d=d.merge(scores[["num","KL_base_to_row_reconstructed"]],on="num",validate="one_to_one")
    assert len(d)==1655
    cross=d.groupby("speaker")[POST].nunique()
    names=set(cross[cross.eq(2)].index)
    assert len(names)==17
    table2=d[d.speaker.isin(names)]
    assert len(table2)==453
    cases=[("main_pooled",d,CONTROLS)]
    cases += [("main_"+bank,d[d.bank.eq(bank)],CONTROLS) for bank in ["fed","ecb","boe"]]
    cases += [("table2_unadjusted",table2,[POST]),("table2_adjusted",table2,CONTROLS)]
    results=[]; headline=[]
    for label,part,controls in cases:
        for source,y in [("saved","KL_base_to_row"),("reconstructed","KL_base_to_row_reconstructed")]:
            result={"model":label,"outcome_source":source,"controls":controls,**fit(part,y,controls)}
            results.append(result)
            headline.append({k:result[k] for k in ["model","outcome_source","n","speakers","crossers"]}|
                            result["coefficients"][POST])
    head=pd.DataFrame(headline)
    reference=pd.read_csv(ROOT/"regression_results_reference.csv")
    for label,scope in [("main_pooled","pooled"),("main_fed","fed"),("main_ecb","ecb"),("main_boe","boe"),("table2_adjusted","original17")]:
        old=reference[(reference.scope==scope)&(reference.threshold==.2)&(reference.term==POST)].iloc[0]
        now=head[(head.model==label)&(head.outcome_source=="saved")].iloc[0]
        for col in ["estimate","se","ci_low","ci_high"]:
            assert abs(float(old[col])-float(now[col]))<1e-9,(label,col)
    unadj=head[(head.model=="table2_unadjusted")&(head.outcome_source=="saved")].iloc[0]
    assert abs(unadj.estimate-.745189)<1e-6
    head.to_csv(out/"regression_comparison.csv",index=False)
    (out/"regression_comparison.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    print(head.to_string(index=False))
    print("Saved-outcome estimates and intervals reproduce the prior corrected analyses.")
if __name__=="__main__":
    main()
