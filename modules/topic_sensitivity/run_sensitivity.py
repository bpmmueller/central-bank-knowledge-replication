"""Bounded topic-count, seed and benchmark sensitivity, specified in analysis_plan.json.
Reuses the frozen DTM and K20 seed42 model; no tuning after viewing new results.
"""
from __future__ import annotations
import os
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
from pathlib import Path
import json, hashlib, time, sys, platform, importlib.metadata
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from scipy.sparse import load_npz
from scipy.stats import spearmanr, t, entropy
from sklearn.decomposition import LatentDirichletAllocation
import joblib
from threadpoolctl import threadpool_info

ROOT=Path(__file__).resolve().parent
IN=ROOT/"inputs"; OUT=ROOT/"results"
POST="post20080915"
CONTROLS=[POST,"chair_at_speech","pre_meeting_7d","post_meeting_7d"]
START=time.monotonic()

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write_json(path,value): Path(path).write_text(json.dumps(value,indent=2,default=str)+"\n",encoding="utf-8")
def status(stage,**kw):
    row={"stage":stage,"utc":datetime.now(timezone.utc).isoformat(),"elapsed_seconds":round(time.monotonic()-START,2),**kw}
    write_json(ROOT/"run_status.json",row)
    print(json.dumps(row),flush=True)

def fit(part,outcome,controls):
    part=part.reset_index(drop=True)
    codes,names=pd.factorize(part.speaker,sort=True)
    n=len(part);g=len(names)
    yy=part[outcome].to_numpy(float)
    wy=(part[outcome]-part.groupby("speaker")[outcome].transform("mean")).to_numpy(float)
    w=(part[controls]-part.groupby("speaker")[controls].transform("mean")).to_numpy(float)
    keep=[];omitted=[]
    for j,c in enumerate(controls):
        if np.linalg.matrix_rank(w[:,keep+[j]])>len(keep):keep.append(j)
        else:omitted.append(c)
    assert 0 in keep
    x=w[:,keep];k=g+len(keep)
    assert n>k and g>1
    b=np.linalg.lstsq(x,wy,rcond=None)[0];e=wy-x@b
    bread=np.linalg.inv(x.T@x)
    cluster=np.zeros((g,len(keep)));np.add.at(cluster,codes,x*e[:,None])
    v=bread@(cluster.T@cluster)@bread*g/(g-1)*(n-1)/(n-k)
    assert np.diag(v).min()>-1e-12
    se=np.sqrt(np.maximum(np.diag(v),0));q=t.ppf(.975,g-1)
    normal=float(np.max(np.abs(x.T@e)));assert normal<1e-7
    sd=float(np.std(yy,ddof=1))
    result={"n":n,"speakers":g,"crossers":int(part.groupby("speaker")[POST].nunique().eq(2).sum()),
            "rank":k,"df":g-1,"omitted":omitted,"outcome_sd":sd,"normal_equation_error":normal,"coefficients":{}}
    for j,index in enumerate(keep):
        result["coefficients"][controls[index]]={"estimate":float(b[j]),"se":float(se[j]),
            "p":float(2*t.sf(abs(b[j]/se[j]),g-1)),"ci_low":float(b[j]-q*se[j]),"ci_high":float(b[j]+q*se[j]),
            "standardized_estimate":float(b[j]/sd),"standardized_ci_low":float((b[j]-q*se[j])/sd),
            "standardized_ci_high":float((b[j]+q*se[j])/sd)}
    return result

def dummy_check(part,expected):
    part=part.reset_index(drop=True)
    cov=[c for c in CONTROLS if c not in expected["omitted"]]
    a=pd.concat([pd.DataFrame({"constant":np.ones(len(part))}),part[cov].astype(float),
                 pd.get_dummies(part.speaker,drop_first=True,dtype=float)],axis=1).to_numpy()
    yy=part["outcome"].to_numpy(float)
    bb=np.linalg.lstsq(a,yy,rcond=None)[0];ee=yy-a@bb
    assert np.linalg.matrix_rank(a)==a.shape[1]
    pinv=np.linalg.pinv(a);bread=pinv@pinv.T
    codes,names=pd.factorize(part.speaker,sort=True);g=len(names);n,k=a.shape
    cluster=np.zeros((g,k));np.add.at(cluster,codes,a*ee[:,None])
    vv=bread@(cluster.T@cluster)@bread*g/(g-1)*(n-1)/(n-k)
    max_b=0.;max_se=0.
    for j,c in enumerate(cov,1):
        max_b=max(max_b,abs(bb[j]-expected["coefficients"][c]["estimate"]))
        max_se=max(max_se,abs(np.sqrt(vv[j,j])-expected["coefficients"][c]["se"]))
    assert max_b<1e-8 and max_se<1e-8
    return {"coefficient_max_error":float(max_b),"se_max_error":float(max_se)}

def kl(theta,weights):
    q=weights@theta;q=q/q.sum()
    assert (theta>0).all() and (q>0).all()
    forward=np.sum(q[None,:]*(np.log(q)[None,:]-np.log(theta)),axis=1)
    reverse=np.sum(theta*(np.log(theta)-np.log(q)[None,:]),axis=1)
    assert np.isfinite(forward).all() and np.isfinite(reverse).all()
    assert forward.min()>-1e-12 and reverse.min()>-1e-12
    assert np.max(np.abs(entropy(q[:,None],theta.T,axis=0)-forward))<1e-12
    return q,forward,reverse

def main():
    assert not (OUT/"sensitivity_summary.json").exists(),"Completed sensitivity results exist; do not overwrite."
    plan=json.loads((ROOT/"analysis_plan.json").read_text(encoding="utf-8"))
    provenance=json.loads((ROOT/"input_provenance.json").read_text(encoding="utf-8"))
    assert sha(ROOT/"analysis_plan.json")==provenance["analysis_plan_sha256"]
    for name,item in provenance["files"].items():
        assert sha(ROOT/name)==item["sha256"],name
    status("inputs_verified",plan_sha256=provenance["analysis_plan_sha256"])
    versions={p:importlib.metadata.version(p) for p in ("numpy","pandas","scipy","scikit-learn","nltk","joblib","threadpoolctl")}
    oldenv=json.loads((IN/"source_environment.json").read_text(encoding="utf-8"))
    for p,v in versions.items():assert v==oldenv["versions"][p],(p,v)
    write_json(OUT/"environment.json",{"python":sys.version,"platform":platform.platform(),"versions":versions,
                                      "threadpools":threadpool_info(),"executable":sys.executable})
    ref=pd.read_csv(IN/"reference_outputs.csv").sort_values("num").reset_index(drop=True)
    ids=ref.num.to_numpy(int)
    assert np.array_equal(ids,np.arange(1,4978))
    bench=pd.read_csv(IN/"benchmark_membership.csv")
    assert len(bench)==102 and bench.num.is_unique
    bmask=np.isin(ids,bench.num.to_numpy(int))
    weights=np.zeros(len(ref));weights[bmask]=1/102
    assert np.isclose(weights.sum(),1)
    bank_by_id=ref.set_index("num").bank
    assert bank_by_id.loc[bench.num].tolist()==bench.bank.tolist()
    bmeta=bench.copy().sort_values("num").reset_index(drop=True)
    bmeta["original"]=1/102
    banks=sorted(bench.bank.unique().tolist())
    assert banks==["boe","canada","ecb","fed","rba","rbnz"]
    benchmark_weights={"original":weights}
    equal=np.zeros(len(ref))
    for bank in banks:
        bid=bench.loc[bench.bank.eq(bank),"num"].to_numpy(int)
        equal[np.isin(ids,bid)]=1/(len(banks)*len(bid))
    benchmark_weights["equal_bank_weights"]=equal
    for bank in banks:
        bid=bench.loc[~bench.bank.eq(bank),"num"].to_numpy(int)
        w=np.zeros(len(ref));w[np.isin(ids,bid)]=1/len(bid)
        benchmark_weights["leave_out_"+bank]=w
    prior=bench.loc[bench.date.lt(plan["pre_crisis_cutoff_exclusive"]),"num"].to_numpy(int)
    assert len(prior)==31
    w=np.zeros(len(ref));w[np.isin(ids,prior)]=1/len(prior)
    benchmark_weights["pre_crisis"]=w
    for name,w in benchmark_weights.items():
        assert np.isclose(w.sum(),1) and (w>=0).all() and np.all(w[~bmask]==0)
        bmeta[name]=w[bmeta.num.to_numpy(int)-1]
    bmeta.to_csv(OUT/"benchmark_membership_weights.csv",index=False)
    original_main=pd.read_csv(IN/"regression_reference.csv").sort_values("num").reset_index(drop=True)
    assert len(original_main)==1655 and original_main.core_cb_index_tfidf.ge(.2).all()
    assert np.max(np.abs(original_main.KL_base_to_row.to_numpy()-ref.set_index("num").loc[original_main.num,"KL_base_to_row"].to_numpy()))<1e-12
    precheck=fit(original_main,"KL_base_to_row",CONTROLS)
    assert abs(precheck["coefficients"][POST]["estimate"]-.7267920736033258)<1e-9
    crossed=original_main.groupby("speaker")[POST].nunique()
    table2_names=set(crossed[crossed.eq(2)].index)
    assert len(table2_names)==17
    main_sample=original_main[~original_main.num.isin(bench.num)].copy().reset_index(drop=True)
    table2=main_sample[main_sample.speaker.isin(table2_names)].copy()
    assert len(main_sample)==plan["expected_main_n"] and len(table2)==plan["expected_table2_n"]
    assert table2.groupby("speaker")[POST].nunique().eq(2).all() and table2.speaker.nunique()==17
    manifest=ref[["num","date","bank","year","speaker","core_cb_index_tfidf"]].copy()
    manifest["benchmark_original"]=bmask.astype(int)
    manifest["main_common"]=manifest.num.isin(main_sample.num).astype(int)
    manifest["table2_common"]=manifest.num.isin(table2.num).astype(int)
    manifest.to_csv(OUT/"sample_manifest.csv",index=False)
    main_sample.to_csv(OUT/"common_regression_sample.csv",index=False)
    table2.to_csv(OUT/"common_table2_sample.csv",index=False)
    samples={"main":main_sample,"fed":main_sample[main_sample.bank.eq("fed")],"ecb":main_sample[main_sample.bank.eq("ecb")],
             "boe":main_sample[main_sample.bank.eq("boe")],"table2":table2}
    cases=[("pooled_adjusted",main_sample,CONTROLS),
           ("fed_adjusted",samples["fed"],CONTROLS),("ecb_adjusted",samples["ecb"],CONTROLS),
           ("boe_adjusted",samples["boe"],CONTROLS),("table2_unadjusted",table2,[POST]),("table2_adjusted",table2,CONTROLS)]
    dtm=load_npz(IN/"document_term_matrix.npz")
    vocab=pd.read_csv(IN/"vocabulary.csv")
    assert dtm.shape==(4977,1000) and len(vocab)==1000
    features=vocab.term.to_numpy(str)
    source_params=json.loads((IN/"source_model_parameters.json").read_text(encoding="utf-8"))["lda"]
    metadata=[];thetas={};fit_records=[]
    for k in plan["topic_counts"]:
        for seed in plan["seeds"]:
            name=f"k{k}_seed{seed}";folder=ROOT/"models"/name
            folder.mkdir(parents=True,exist_ok=True)
            expected={**source_params,"n_components":k,"random_state":seed}
            if name==plan["cached_model"] or (folder/"fit_record.json").exists():
                theta=np.load(folder/"document_topic_weights.npy")
                components=np.load(folder/"topic_word_components.npy")
                model=joblib.load(folder/"lda_model.joblib")
                assert model.get_params()==expected
                assert np.max(np.abs(model.transform(dtm[:10])-theta[:10]))<1e-12
                if name==plan["cached_model"]:
                    record={"model":name,"topics":k,"seed":seed,"reused":True,"fit_seconds":None,"iterations":int(model.n_iter_)}
                else:
                    record=json.loads((folder/"fit_record.json").read_text(encoding="utf-8"))
                    assert record["topics"]==k and record["seed"]==seed and record["iterations"]==model.n_iter_
                    record["loaded_from_completed_checkpoint"]=True
                status("reused_completed_model",model=name)
            else:
                assert not (folder/"fit_record.json").exists(),"Previously fitted model requires inspection before overwrite."
                model=LatentDirichletAllocation(n_components=k,random_state=seed)
                assert model.get_params()==expected
                status("fitting_model",model=name,topics=k,seed=seed)
                tick=time.monotonic();model.fit(dtm);fit_seconds=time.monotonic()-tick
                status("transforming_model",model=name,fit_seconds=round(fit_seconds,2))
                theta=model.transform(dtm);components=model.components_
                np.save(folder/"document_topic_weights.npy",theta)
                np.save(folder/"topic_word_components.npy",components)
                joblib.dump(model,folder/"lda_model.joblib",compress=3)
                record={"model":name,"topics":k,"seed":seed,"reused":False,"fit_seconds":fit_seconds,"iterations":int(model.n_iter_)}
            assert theta.shape==(4977,k) and components.shape==(k,1000)
            assert (theta>0).all() and np.isfinite(theta).all()
            assert np.max(np.abs(theta.sum(1)-1))<1e-12
            words=[]
            for j,row in enumerate(components):
                words.append(f"Topic {j+1}: "+", ".join(features[row.argsort()[-20:][::-1]]))
            (folder/"top_words.txt").write_text("\n\n".join(words)+"\n",encoding="utf-8")
            write_json(folder/"model_parameters.json",model.get_params())
            write_json(folder/"fit_record.json",record)
            thetas[name]=theta;fit_records.append(record)
            metadata.append({"variant":name,"group":"topic_model","topics":k,"seed":seed,"model":name,
                             "benchmark":"original","benchmark_n":102,"label":f"{k} topics; seed {seed}"})
            status("model_completed",model=name)
    cached=thetas[plan["cached_model"]]
    scores={"saved_original":ref.KL_base_to_row.to_numpy(float)}
    reverse={"saved_original":ref.KL_row_to_base.to_numpy(float)}
    definitions=[{"variant":"saved_original","group":"reference","topics":20,"seed":42,"model":"historical_saved",
                  "benchmark":"original","benchmark_n":102,"label":"Saved original scores"}]+metadata
    vectors={}
    for item in metadata:
        q,f,r=kl(thetas[item["model"]],weights)
        vectors[item["variant"]]=q.tolist();scores[item["variant"]]=f;reverse[item["variant"]]=r
    source_kl=pd.read_csv(IN/"source_kl_comparison.csv").sort_values("num")
    assert np.max(np.abs(scores[plan["cached_model"]]-source_kl.KL_base_to_row_reconstructed.to_numpy()))<1e-12
    for name in plan["benchmark_variants"]:
        key="benchmark_"+name
        q,f,r=kl(cached,benchmark_weights[name])
        vectors[key]=q.tolist();scores[key]=f;reverse[key]=r
        definitions.append({"variant":key,"group":"benchmark","topics":20,"seed":42,"model":plan["cached_model"],
                            "benchmark":name,"benchmark_n":int((benchmark_weights[name]>0).sum()),"label":name})
    scoretable=pd.DataFrame({"num":ids,**scores});scoretable.to_csv(OUT/"kl_forward_scores.csv",index=False)
    pd.DataFrame({"num":ids,**reverse}).to_csv(OUT/"kl_reverse_scores.csv",index=False)
    write_json(OUT/"variant_definitions.json",definitions);write_json(OUT/"benchmark_vectors.json",vectors)
    status("comparing_rankings_and_regressions",variants=len(definitions))
    ranks=[];models=[];headline=[]
    for item in definitions:
        key=item["variant"]
        for sample,part in samples.items():
            ix=part.num.to_numpy(int)-1
            yy=scores[key][ix]
            ranks.append({"variant":key,"sample":sample,"n":len(ix),"mean":float(np.mean(yy)),"sd":float(np.std(yy,ddof=1)),
                "pearson_vs_saved":float(np.corrcoef(yy,scores["saved_original"][ix])[0,1]),
                "spearman_vs_saved":float(spearmanr(yy,scores["saved_original"][ix]).statistic),
                "pearson_vs_reconstructed20":float(np.corrcoef(yy,scores[plan["cached_model"]][ix])[0,1]),
                "spearman_vs_reconstructed20":float(spearmanr(yy,scores[plan["cached_model"]][ix]).statistic)})
        for label,part,controls in cases:
            use=part.copy();use["outcome"]=scores[key][use.num.to_numpy(int)-1]
            result={"variant":key,"specification":label,**fit(use,"outcome",controls)}
            models.append(result)
            headline.append({k:result[k] for k in ["variant","specification","n","speakers","crossers","outcome_sd"]}|
                            result["coefficients"][POST])
    ranks=pd.DataFrame(ranks);head=pd.DataFrame(headline)
    ranks.to_csv(OUT/"score_comparisons.csv",index=False)
    head.to_csv(OUT/"regression_summary.csv",index=False)
    write_json(OUT/"regression_details.json",models)
    independent={}
    for key in ["saved_original","benchmark_pre_crisis"]:
        use=main_sample.copy();use["outcome"]=scores[key][use.num.to_numpy(int)-1]
        expected=next(m for m in models if m["variant"]==key and m["specification"]=="pooled_adjusted")
        independent[key]=dummy_check(use,expected)
    checks={"input_hashes_verified":True,"plan_hash_verified":True,"existing_K20_scores_match":True,
        "existing_K20_model_reload_transform_match":True,"all_topic_rows_positive_and_normalized":True,
        "KL_checked_against_scipy_entropy":True,"fixed_sample_ids":True,"main_n":len(main_sample),"table2_n":len(table2),
        "table2_crossers":len(table2_names),"all_original_benchmark_ids_excluded_from_evaluation":True,
        "old_full_sample_pooled_estimate_reproduced":precheck["coefficients"][POST]["estimate"],
        "independent_dummy_checks":independent,"max_normal_equation_error":max(m["normal_equation_error"] for m in models)}
    write_json(OUT/"verification.json",checks)
    summary={"status":"completed","date":"2026-12-17","plan_sha256":provenance["analysis_plan_sha256"],
        "elapsed_seconds":time.monotonic()-START,"fits":fit_records,"sample_counts":{k:len(v) for k,v in samples.items()},
        "benchmark_counts":bench.groupby("bank").size().to_dict(),"pre_crisis_benchmark_n":len(prior),
        "variants":definitions,"main_rank_comparisons":ranks[ranks["sample"].eq("main")].to_dict("records"),
        "headline_regressions":head[head.specification.isin(["pooled_adjusted","table2_adjusted"])].to_dict("records"),
        "scope":"Six topic-model configurations total; eight benchmark variants on reconstructed K20 seed42; saved-score comparison on common samples.",
        "interpretation_warning":"Original scores remain the paper reference. These results assess sensitivity of distance from the benchmark, not hubris or private beliefs."}
    write_json(OUT/"sensitivity_summary.json",summary)
    status("completed",models=6,additional_fits=5,benchmark_variants=8,regressions=len(models))
    print(head[head.specification.isin(["pooled_adjusted","table2_adjusted"])].to_string(index=False),flush=True)

if __name__=="__main__":
    try:main()
    except Exception as exc:
        status("failed",error=f"{type(exc).__name__}: {exc}")
        raise
