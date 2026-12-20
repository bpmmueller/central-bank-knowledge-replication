"""Replacement Table 2. Run: python -X utf8 estimate_table2.py
Requires Python 3.10+, numpy, pandas. Input frozen at 1,655 speeches.
No network access. Does not edit the master manuscript.
"""
from pathlib import Path
import hashlib, json, platform
import numpy as np
import pandas as pd
from student_t_utils import tp, critical
ROOT=Path(__file__).resolve().parent
INPUT=ROOT/"chair_at_speech_sample.csv"
Y="KL_base_to_row"; POST="post20080915"
CONTROLS=["chair_at_speech","pre_meeting_7d","post_meeting_7d"]
def write(name,text): (ROOT/name).write_text(text,encoding="utf-8")
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
d=pd.read_csv(INPUT)
assert len(d)==1655 and d.speaker.nunique()==99 and d.num.is_unique
assert (d.groupby("speaker").bank.nunique()==1).all()
assert d[[Y,POST]+CONTROLS+["speaker","date"]].notna().all().all()
pd.to_datetime(d.date.astype(str),format="%Y%m%d",errors="raise")
assert d[POST].equals((d.date>=20080915).astype(int))
for c in [POST]+CONTROLS: assert set(d[c].unique())<={0,1},c
observed=d.groupby("speaker")[POST].nunique()
s=d[d.speaker.isin(observed[observed==2].index)].copy().reset_index(drop=True)
assert len(s)==453 and s.speaker.nunique()==17
assert (s.groupby("speaker")[POST].nunique()==2).all()
assert s.groupby("bank").speaker.nunique().to_dict()=={"boe":8,"ecb":6,"fed":3}
assert abs(tp(1,1)-.5)<1e-12 and abs(critical(16)-2.1199052992210112)<1e-8
checks=[]
def fit(label,part,covariates):
    part=part.reset_index(drop=True)
    xdf=pd.concat([pd.DataFrame({"_cons":np.ones(len(part))}),
        part[covariates].astype(float),
        pd.get_dummies(part.speaker,prefix="speaker",drop_first=True,dtype=float)],axis=1)
    X=xdf.to_numpy(dtype=float); y=part[Y].to_numpy(dtype=float)
    N,K=X.shape; rank=int(np.linalg.matrix_rank(X))
    assert rank==K,(label,"rank deficient",rank,K)
    beta=np.linalg.lstsq(X,y,rcond=None)[0]; errors=y-X@beta
    groups=sorted(part.speaker.unique()); G=len(groups)
    pinv=np.linalg.pinv(X); bread=pinv@pinv.T
    scores=np.array([X[part.speaker.eq(g)].T@errors[part.speaker.eq(g)] for g in groups])
    V=bread@(scores.T@scores)@bread*G/(G-1)*(N-1)/(N-rank)
    assert np.diag(V).min()>-1e-10
    se=np.sqrt(np.maximum(0,np.diag(V)))
    # Independent within transformation checks slopes and clustered covariance.
    W=part[covariates].astype(float)-part.groupby("speaker")[covariates].transform("mean")
    wy=part[Y]-part.groupby("speaker")[Y].transform("mean")
    WX=W.to_numpy(); wb=np.linalg.lstsq(WX,wy.to_numpy(),rcond=None)[0]
    we=wy.to_numpy()-WX@wb; wi=np.linalg.pinv(WX); wbr=wi@wi.T
    ws=np.array([WX[part.speaker.eq(g)].T@we[part.speaker.eq(g)] for g in groups])
    wV=wbr@(ws.T@ws)@wbr*G/(G-1)*(N-1)/(N-rank)
    p=len(covariates)
    slope_error=float(np.max(np.abs(wb-beta[1:1+p])))
    covariance_error=float(np.max(np.abs(wV-V[1:1+p,1:1+p])))
    assert slope_error<1e-10 and covariance_error<1e-10
    checks.append(dict(model=label,n=N,clusters=G,rank=rank,columns=K,
        max_slope_error=slope_error,max_covariance_error=covariance_error))
    q=critical(G-1); coefficients={}
    for c in covariates:
        j=list(xdf.columns).index(c); b,e=float(beta[j]),float(se[j])
        coefficients[c]=dict(estimate=b,se=e,t=b/e,p=float(tp(b/e,G-1)),
                            ci_low=b-q*e,ci_high=b+q*e)
    return dict(model=label,n=N,speakers=G,df=G-1,rank=rank,
        r_squared=float(1-errors@errors/((y-y.mean())@(y-y.mean()))),
        coefficients=coefficients)

models={
    "restricted_unadjusted":fit("restricted_unadjusted",s,[POST]),
    "restricted_adjusted":fit("restricted_adjusted",s,[POST]+CONTROLS),
    "full_unadjusted":fit("full_unadjusted",d,[POST]),
    "full_adjusted":fit("full_adjusted",d,[POST]+CONTROLS)}
assert abs(models["full_adjusted"]["coefficients"][POST]["estimate"]-.7267920736033258)<1e-9
assert abs(models["full_unadjusted"]["coefficients"][POST]["estimate"]
           -models["restricted_unadjusted"]["coefficients"][POST]["estimate"])<1e-10
roster=[]
for (bank,speaker),g in s.groupby(["bank","speaker"]):
    pre,post=g[g[POST]==0],g[g[POST]==1]
    roster.append(dict(bank=bank,speaker=speaker,n=len(g),n_pre=len(pre),n_post=len(post),
        first_date=int(g.date.min()),last_date=int(g.date.max()),
        mean_pre=float(pre[Y].mean()),mean_post=float(post[Y].mean()),
        difference=float(post[Y].mean()-pre[Y].mean()),
        unadjusted_weight_raw=len(pre)*len(post)/len(g),
        chair_switcher=int(g.chair_at_speech.nunique()==2)))
roster=pd.DataFrame(roster)
roster["unadjusted_weight"]=roster.unadjusted_weight_raw/roster.unadjusted_weight_raw.sum()
weighted=float((roster.unadjusted_weight*roster.difference).sum())
assert abs(weighted-models["restricted_unadjusted"]["coefficients"][POST]["estimate"])<1e-10
assert set(roster.loc[roster.chair_switcher.eq(1),"speaker"])=={"Ben S Bernanke","Mervyn King"}
roster.to_csv(ROOT/"speaker_roster_and_weights.csv",index=False)
loo=[]
for speaker in sorted(s.speaker.unique()):
    for key,cov in [("unadjusted",[POST]),("adjusted",[POST]+CONTROLS)]:
        m=fit("leave_out_"+key+"_"+speaker,s[s.speaker!=speaker],cov)
        loo.append(dict(omitted_speaker=speaker,specification=key,
            n=m["n"],speakers=m["speakers"],**m["coefficients"][POST]))
loo=pd.DataFrame(loo)
loo.to_csv(ROOT/"leave_one_speaker_out.csv",index=False)
s.to_csv(ROOT/"table2_sample.csv",index=False)
s.to_stata(ROOT/"table2_sample.dta",write_index=False,version=118)
pd.testing.assert_frame_equal(s,pd.read_stata(ROOT/"table2_sample.dta",convert_categoricals=False),check_dtype=False)
design=pd.concat([s[["num","speaker",Y]],pd.DataFrame({"_cons":np.ones(len(s))}),
    s[[POST]+CONTROLS],pd.get_dummies(s.speaker,prefix="speaker",drop_first=True,dtype=int)],axis=1)
design.to_csv(ROOT/"table2_adjusted_design_matrix.csv",index=False)
rows=[]
for key,m in models.items():
    for term,v in m["coefficients"].items():
        rows.append(dict(model=key,term=term,n=m["n"],speakers=m["speakers"],
            df=m["df"],r_squared=m["r_squared"],**v))
pd.DataFrame(rows).to_csv(ROOT/"table2_results.csv",index=False)
write("table2_results.json",json.dumps(models,indent=2))
a,b=models["restricted_unadjusted"],models["restricted_adjusted"]
pa,pb=a["coefficients"][POST],b["coefficients"][POST]
la=loo[loo.specification.eq("adjusted")]
title="Within-speaker differences in benchmark distance before and after 15 September 2008"
notes=(
    "Dependent variable: KL distance from the uncertainty-oriented benchmark. "
    "Both columns use the same 453 speeches by 17 speakers observed before and on or after "
    "15 September 2008: 3 Federal Reserve, 6 ECB and 8 Bank of England speakers. "
    "There are 231 pre-cutoff and 222 post-cutoff speeches, from 1 December 1998 to 20 May 2014. "
    "Each speech receives equal weight in OLS. Standard errors in parentheses use "
    "speaker-clustered CR1 covariance; confidence intervals and p-values use t(16). "
    "Speaker effects absorb bank indicators and time-invariant gender and economics-PhD indicators. "
    "Chair status is measured on the speech date; only Bernanke and King change chair status "
    "in this sample, so its coefficient does not establish a general leadership effect. "
    "Calendar-year effects are not included in this broad before-and-after comparison. "
    "The estimates do not identify a causal crisis effect, and greater benchmark distance "
    "does not establish overconfidence. The 17-cluster inference does not address common time shocks."
)
labels={POST:"On or after 15 September 2008","chair_at_speech":"Chair on speech date",
    "pre_meeting_7d":"Within 7 days before a policy meeting",
    "post_meeting_7d":"Within 7 days after a policy meeting"}
def cell(m,t):
    if t not in m["coefficients"]: return "--"
    v=m["coefficients"][t]; return f'{v["estimate"]:.3f} ({v["se"]:.3f})'
table=f"# Table 2. {title}\n\n"
table+="| | (1) Speaker effects | (2) Speaker effects and controls |\n|---|---:|---:|\n"
for t in [POST]+CONTROLS: table+=f"| {labels[t]} | {cell(a,t)} | {cell(b,t)} |\n"
table+=f'| Post-cutoff 95% confidence interval | [{pa["ci_low"]:.3f}, {pa["ci_high"]:.3f}] | [{pb["ci_low"]:.3f}, {pb["ci_high"]:.3f}] |\n'
table+="| Post-cutoff p-value | <0.001 | <0.001 |\n| Speaker fixed effects | Yes | Yes |\n| Speeches | 453 | 453 |\n| Speakers / clusters | 17 | 17 |\n"
table+=f'| R-squared | {a["r_squared"]:.3f} | {b["r_squared"]:.3f} |\n\nNotes: '+notes+"\n"
write("Table2_Replacement.md",table)
latex=[r"% Requires \usepackage{booktabs}. Replaces existing Table 2.",
    r"\begin{table}[htbp]",r"\centering",r"\caption{"+title+"}",
    r"\label{tab:within_speaker_before_after}",r"\begin{tabular}{p{0.56\linewidth}cc}",r"\toprule",
    r"& (1) & (2) \\",r"& Baseline & With controls \\",r"\midrule"]
for t in [POST]+CONTROLS:
    vals=[]; ses=[]
    for m in [a,b]:
        v=m["coefficients"].get(t)
        vals.append(f'{v["estimate"]:.3f}' if v else "--")
        ses.append(f'({v["se"]:.3f})' if v else "")
    latex+=[labels[t]+" & "+" & ".join(vals)+r" \\"," & "+" & ".join(ses)+r" \\"]
latex+=["Post-cutoff 95\\% CI & "+f'[{pa["ci_low"]:.3f}, {pa["ci_high"]:.3f}] & [{pb["ci_low"]:.3f}, {pb["ci_high"]:.3f}]'+r" \\",
    r"Post-cutoff $p$-value & $<0.001$ & $<0.001$ \\",
    r"Speaker fixed effects & Yes & Yes \\",r"Speeches & 453 & 453 \\",
    r"Speakers / clusters & 17 & 17 \\",
    f'R-squared & {a["r_squared"]:.3f} & {b["r_squared"]:.3f}'+r" \\",
    r"\bottomrule",r"\end{tabular}",r"\par\smallskip",
    r"\begin{minipage}{0.98\textwidth}\footnotesize","Notes: "+notes.replace("%",r"\%"),
    r"\end{minipage}",r"\end{table}",""]
write("Table2_Replacement.tex","\n".join(latex))
paragraph=(
    "To make the within-speaker comparison explicit, Table 2 restricts the sample to speakers "
    "with at least one speech before and at least one speech on or after 15 September 2008. "
    "This yields 453 speeches by 17 speakers: three from the Federal Reserve, six from the ECB "
    "and eight from the Bank of England. Inclusion therefore depends on observed speeches "
    "on both sides of the cutoff, rather than tenure alone. With speaker fixed effects, "
    "the estimated post-cutoff difference in KL distance from the uncertainty-oriented benchmark "
    f'is {pa["estimate"]:.3f}. It is {pb["estimate"]:.3f} after controlling for chair status on the speech date '
    f'and proximity to policy meetings (95% confidence interval [{pb["ci_low"]:.3f}, {pb["ci_high"]:.3f}]). '
    "In the unadjusted specification, the full-sample speaker-fixed-effects estimate is identical, "
    "because speakers observed on only one side contribute no within-speaker variation in the "
    "post-cutoff indicator. The restricted analysis makes the source of identification transparent "
    "and checks sensitivity to the sample used to estimate the controls.\n\n"
    "The positive difference also survives omitting each of the 17 speakers in turn: the adjusted "
    f'estimates range from {la.estimate.min():.3f} to {la.estimate.max():.3f}. '
    "The comparison holds speaker composition constant, but speech topics, policy responsibilities "
    "and economic conditions may still change. With no untreated comparison group, it is a "
    "descriptive before-and-after association, not an estimate of the causal effect of the crisis. "
    "The reported speaker-clustered uncertainty also does not account for shocks shared across speakers. "
    "Greater distance from the benchmark should not be interpreted as evidence of greater overconfidence."
)
write("Replacement_Manuscript_Text.md",
    "# Replacement passage for Table 2\n\n"
    "Replace the passage beginning \"In the baseline specifications reported in Table 1\" "
    "(printed page 15) through \"reinforcing the crisis effect identified in the full sample\" "
    "(printed page 16), and replace the existing Table 2. PDF page numbers are 16-17.\n\n"+paragraph+"\n")
write("Replacement_Manuscript_Text.tex",
    "% Replaces the two paragraphs immediately before the original Table 2.\n\n"
    +paragraph.replace("Table 2",r"Table~\ref{tab:within_speaker_before_after}").replace("%",r"\%")+"\n")
response=(
    "We thank the reviewer for identifying the identification problem in Table 2. "
    "We agree that a correctly defined tenure-spanning indicator is absorbed by speaker fixed "
    "effects and that its interaction with the post-crisis indicator cannot be separately identified "
    "from the post-crisis coefficient in this design. We have removed that specification and the "
    "difference-in-differences interpretation. The replacement table reports a descriptive "
    "within-speaker comparison for the 17 speakers with observed speeches on both sides of "
    "15 September 2008 (453 speeches), with and without contemporaneous chair status and "
    "meeting-proximity controls. We have corrected the sample description, report "
    "speaker-clustered uncertainty, and provide the speaker roster, design matrix and "
    "leave-one-speaker-out checks in the replication material. The revised discussion explicitly "
    "limits the result to an association in benchmark distance, without a causal or overconfidence claim."
)
write("Draft_Reviewer_Response.md",
    "# Draft response: Table 2\n\n"
    "For the final response letter after the replacement table and passage have been inserted "
    "into the editable manuscript. Add page references at that stage.\n\n"+response+"\n")
bankrows=[]
for bank,g in s.groupby("bank"):
    bankrows.append(f"| {bank.upper()} | {g.speaker.nunique()} | {(g[POST]==0).sum()} | {(g[POST]==1).sum()} | {len(g)} |")
findings=(
    "# Table 2 replacement: results and implementation record\n\n"
    "Prepared 9 December 2026. The submitted draft_Proof_hi Central Bankers 20270610.pdf "
    "(PDF pages 16-17) contains the passage and table to replace. No editable master manuscript "
    "was available to edit, so this package supplies insertion files and a draft reviewer response. "
    "The submitted PDF and previous analysis packages have not been modified.\n\n"
    +table.replace("# Table 2.","## Table 2.")+"\n"
    "## Interpretation and scope\n\n"+paragraph+"\n\n"
    f'The adjusted full-sample post-cutoff coefficient is {models["full_adjusted"]["coefficients"][POST]["estimate"]:.6f} '
    "(1,655 speeches; 99 speakers), matching the prior corrected analysis. The restricted adjusted "
    "estimate differs because controls are estimated on the restricted sample. This check is not "
    "independent confirmation of a crisis mechanism.\n\n"
    "The restricted chair coefficient is positive and conventionally significant, but is "
    "identified from only Bernanke and King changing chair status. It does not supersede "
    "the full-sample or supplementary results and is not treated as a new substantive finding.\n\n"
    "## Sample and influence\n\n"
    "| Bank | Speakers | Pre-cutoff | Post-cutoff | Speeches |\n|---|---:|---:|---:|---:|\n"
    +"\n".join(bankrows)+"\n\n"
    f'Across the 17 adjusted leave-one-speaker-out fits, the post coefficient lies in '
    f'[{la.estimate.min():.6f}, {la.estimate.max():.6f}]; the largest conventional '
    f'p-value is {la.p.max():.6g}. Each fit has 16 clusters and uses t(15). '
    "These diagnostics check individual influence; they do not remedy shared shocks, "
    "small-cluster limitations, changing speech selection or topic composition. This is not a "
    "balanced panel: the number and timing of speeches differ across speakers.\n\n"
    "The roster includes weights n_pre*n_post/(n_pre+n_post), normalized to sum to one. "
    "These reproduce the unadjusted fixed-effects coefficient as a weighted mean of speaker "
    "before/after differences. They are not the adjusted model's weights.\n\n"
    "## Corrections relative to the original Table 2\n\n"
    "- The tenure-span main effect and post-by-span interaction are removed. With a correctly "
    "defined speaker-constant span flag, the main effect is absorbed and the within-speaker "
    "post and interaction columns coincide.\n"
    "- The original stradle_2008 variable is retained for provenance but not used: its "
    "within-speaker changes conflict with the stated tenure-span definition.\n"
    "- Eligibility uses observed pre/post speeches: 17 speakers, rather than the "
    "manuscript's 19 tenure-spanning officials.\n"
    "- Bank and time-invariant personal attributes are absorbed by speaker effects. Their "
    "substantive associations belong in the separate supplementary regressions.\n"
    "- The claim that the baseline speaker-FE post estimate mainly uses cross-sectional "
    "variation is removed. Noncrossers supply no direct within-speaker post variation.\n"
    "- The title, dependent-variable label and interpretation now refer to benchmark distance. "
    "The comparison is not called difference-in-differences or a causal crisis effect.\n\n"
    "## Verification and remaining manuscript work\n\n"
    "All design matrices have full column rank. Independently demeaned regressions reproduce "
    "slopes and clustered covariance from explicit speaker-dummy models. The full corrected "
    "coefficient matches the earlier analysis; unadjusted full and restricted coefficients coincide. "
    "All dates agree with the cutoff, every retained speaker appears in both periods, and the "
    "DTA round-trip preserves the data. Stata code is supplied but was not executed in this "
    "environment. LaTeX source was generated but not compiled here.\n\n"
    "The insertion files cover Table 2 and its preceding explanation. The neighboring Table 1, "
    "Figure 3 and Figure 4 discussion still needs the previously agreed changes to identification, "
    "fixed traits and benchmark-distance terminology when the master manuscript is edited. "
    "The reviewer paragraph is a draft written for that completed revision.\n"
)
write("Table2_Findings.md",findings)
verification=dict(date="2026-12-09",input_sha256=sha(INPUT),python=platform.python_version(),
    numpy=np.__version__,pandas=pd.__version__,sample_size=len(s),speakers=s.speaker.nunique(),
    cutoff=20080915,pre=int((s[POST]==0).sum()),post=int((s[POST]==1).sum()),
    chair_switchers=roster.loc[roster.chair_switcher.eq(1),"speaker"].tolist(),
    unadjusted_weighted_mean=weighted,model_checks=checks,stata_executed=False,
    latex_compiled=False,master_manuscript_edited=False)
write("verification.json",json.dumps(verification,indent=2))
print(json.dumps(dict(unadjusted=pa,adjusted=pb,n=len(s),speakers=17,
    loo_adjusted_range=[float(la.estimate.min()),float(la.estimate.max())],
    loo_adjusted_max_p=float(la.p.max()),checked_models=len(checks)),indent=2))
