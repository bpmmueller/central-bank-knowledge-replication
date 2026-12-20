"""Reconstruct the December 2025 20-topic model and compare saved outputs.
Inputs remain unchanged. No alternative seeds, topic counts, filtering, or text repairs.
"""
from __future__ import annotations
import os
for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
import argparse, csv, gzip, hashlib, importlib.metadata, json, platform, re, shutil, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str)+"\n", encoding="utf-8")

def scalar(x):
    if x is None:
        return ""
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT/"input"/"Full consolidated speeches 20251221.xlsx")
    parser.add_argument("--output", type=Path, default=ROOT/"results")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    def status(stage, **details):
        value = {"stage":stage,"utc":datetime.now(timezone.utc).isoformat(),"elapsed_seconds":round(time.monotonic()-start,2),**details}
        write_json(out/"run_status.json", value)
        print(json.dumps(value, ensure_ascii=True), flush=True)

    status("checking_dependencies")
    import numpy as np
    import pandas as pd
    import scipy
    from scipy.optimize import linear_sum_assignment
    from scipy.sparse import save_npz
    from scipy.stats import spearmanr
    import sklearn
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.decomposition import LatentDirichletAllocation
    import nltk
    import joblib
    from threadpoolctl import threadpool_info
    from openpyxl import load_workbook
    nltk.data.path.insert(0, str(ROOT/"nltk_data"))
    # Fail rather than substitute a tokenizer, stopword list, or lemmatizer.
    nltk.word_tokenize("Central banks acknowledge uncertainty.")
    english_stopwords = nltk.corpus.stopwords.words("english")
    assert nltk.stem.WordNetLemmatizer().lemmatize("banks") == "bank"
    versions = {p:importlib.metadata.version(p) for p in ("numpy","pandas","scipy","scikit-learn","nltk","openpyxl","joblib","threadpoolctl")}
    tokenizer_dir = Path(str(nltk.data.find("tokenizers/punkt_tab/english/")))
    resource_info = {
        "english_stopwords_count":len(english_stopwords),
        "english_stopwords_sha256":hashlib.sha256(nltk.corpus.stopwords.raw("english").encode("utf-8")).hexdigest(),
        "wordnet_version":nltk.corpus.wordnet.get_version(),
        "punkt_english":{p.name:sha256(p) for p in sorted(tokenizer_dir.iterdir()) if p.is_file()},
    }
    # Copy the actual language resources to make the reconstruction independently usable.
    corpus_dir = ROOT/"nltk_data"/"corpora"
    (corpus_dir/"stopwords").mkdir(parents=True, exist_ok=True)
    (corpus_dir/"stopwords"/"english").write_text(nltk.corpus.stopwords.raw("english"),encoding="utf-8")
    local_punkt = ROOT/"nltk_data"/"tokenizers"/"punkt_tab"/"english"
    local_punkt.mkdir(parents=True, exist_ok=True)
    for p in tokenizer_dir.iterdir():
        if p.is_file() and p.resolve() != (local_punkt/p.name).resolve():
            shutil.copyfile(p, local_punkt/p.name)
    wordnet_pointer = nltk.data.find("corpora/wordnet.zip")
    wordnet_path = Path(str(wordnet_pointer).split(".zip")[0]+".zip")
    resource_info["wordnet_zip_sha256"] = sha256(wordnet_path)
    if wordnet_path.resolve() != (corpus_dir/"wordnet.zip").resolve():
        shutil.copyfile(wordnet_path,corpus_dir/"wordnet.zip")
    environment = {"python":sys.version,"executable":sys.executable,"platform":platform.platform(),
                   "versions":versions,"resources":resource_info,"threadpools":threadpool_info(),
                   "original_software_versions":"not documented in supplied December 2025 code",
                   "thread_limits":{k:os.environ[k] for k in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS")}}
    write_json(out/"environment.json", environment)
    (ROOT/"requirements-recorded.txt").write_text("\n".join(f"{k}=={v}" for k,v in versions.items())+"\n",encoding="utf-8")
    if args.preflight_only:
        status("preflight_passed",versions=versions,resources=resource_info)
        return
    if (out/"reconstruction_summary.json").exists():
        raise RuntimeError("A completed result already exists. Choose a new --output directory for another run.")
    source_hash = sha256(args.input)
    status("reading_original_workbook",input_sha256=source_hash)
    # The supplied code uses read_excel() with its default first worksheet.
    data = pd.read_excel(args.input)
    required = ["num","date","bank","year","type","speakers","text"]
    assert data.columns.tolist() == required, data.columns.tolist()
    assert len(data) == 4977
    ids = data["num"].astype(int).to_numpy()
    assert np.array_equal(ids,np.arange(1,4978)), "Unexpected document ordering"
    assert data["text"].notna().all()
    assert data["text"].map(lambda t:len(str(t).strip())>0).all()
    original = pd.read_csv(ROOT/"reference_outputs.csv").set_index("num").loc[ids].reset_index()
    benchmark_manifest = pd.read_csv(ROOT/"benchmark_membership.csv")
    benchmark_ids = set(benchmark_manifest["num"].astype(int))
    assert len(benchmark_ids)==102 and benchmark_ids <= set(ids)
    benchmark_mask = np.array([int(i) in benchmark_ids for i in ids],dtype=bool)
    # The current workbook type flags are intentionally NOT used to define the benchmark.
    manifest=data[required[:-1]].copy()
    manifest["benchmark_original"] = benchmark_mask.astype(int)
    manifest["characters"]=data["text"].map(lambda t:len(str(t)))
    manifest["at_excel_character_limit"]=(manifest["characters"]==32767).astype(int)
    manifest["text_sha256"]=data["text"].map(lambda t:hashlib.sha256(str(t).encode("utf-8")).hexdigest())
    manifest.to_csv(out/"input_manifest.csv",index=False,encoding="utf-8")
    input_info={"source_path":str(args.input.resolve()),"source_sha256":source_hash,
                "reference_sha256":sha256(ROOT/"reference_outputs.csv"),
                "benchmark_manifest_sha256":sha256(ROOT/"benchmark_membership.csv"),
                "preprocessing_source_sha256":sha256(ROOT/"original_preprocessing.py"),
                "n":len(data),"benchmark_n":int(benchmark_mask.sum()),
                "source_type_1_count":int(data["type"].eq(1).sum()),
                "excel_capped_n":int(manifest["at_excel_character_limit"].sum()),
                "text_changes":"none","filter_during_training":"none"}
    write_json(out/"input_provenance.json", input_info)
    import original_preprocessing as preprocessing
    status("preprocessing",documents=len(data))
    processed = []
    processed_path=out/"processed_documents.jsonl.gz"
    with gzip.open(processed_path,"wt",encoding="utf-8",newline="\n") as cache:
        for i,t in enumerate(data["text"]):
            tokens=preprocessing.preprocess_text(t)
            value=" ".join(tokens)
            processed.append(value)
            cache.write(json.dumps({"num":int(ids[i]),"processed_string":value},ensure_ascii=False)+"\n")
            if (i+1)%100==0 or i+1==len(data):
                status("preprocessing",done=i+1,total=len(data))
    status("vectorizing")
    vectorizer = CountVectorizer(max_df=0.95,min_df=2,max_features=1000)
    dtm=vectorizer.fit_transform(processed)
    features=vectorizer.get_feature_names_out()
    assert dtm.shape==(4977,1000)
    row_totals=np.asarray(dtm.sum(axis=1)).ravel()
    assert (row_totals>0).all(),"Empty vectorized document"
    save_npz(out/"document_term_matrix.npz",dtm)
    pd.DataFrame({"term":features,"total_count":np.asarray(dtm.sum(axis=0)).ravel(),
                  "document_count":np.asarray((dtm>0).sum(axis=0)).ravel()}).to_csv(out/"vocabulary.csv",index=False)
    joblib.dump(vectorizer,out/"count_vectorizer.joblib",compress=3)
    model=LatentDirichletAllocation(n_components=20,random_state=42)
    write_json(out/"model_parameters.json",{"lda":model.get_params(),"vectorizer":vectorizer.get_params()})
    status("fitting_lda",shape=list(dtm.shape),nonzero_entries=int(dtm.nnz),topics=20,seed=42,max_iter=model.max_iter)
    fit_start=time.monotonic()
    model.fit(dtm)
    fit_seconds=time.monotonic()-fit_start
    status("transforming_documents",fit_seconds=round(fit_seconds,2),iterations=int(model.n_iter_))
    theta=model.transform(dtm)
    assert theta.shape==(4977,20)
    assert np.isfinite(theta).all() and (theta>0).all()
    assert np.allclose(theta.sum(axis=1),1,atol=1e-12,rtol=0)
    np.save(out/"document_topic_weights.npy",theta)
    np.save(out/"topic_word_components.npy",model.components_)
    joblib.dump(model,out/"lda20_seed42.joblib",compress=3)
    columns=[f"Topic_{j}" for j in range(1,21)]
    pd.concat([data[["num","date","bank","year","speakers"]].reset_index(drop=True),
               pd.DataFrame(theta,columns=columns)],axis=1).to_csv(out/"document_topic_weights.csv",index=False)
    topwords={}
    with (out/"reconstructed_topic_words.txt").open("w",encoding="utf-8") as f:
        for k,topic in enumerate(model.components_):
            words=features[topic.argsort()[-20:][::-1]].tolist()
            topwords[k+1]=words
            f.write(f"Topic {k+1}: "+", ".join(words)+"\n\n")
    status("comparing_saved_results")
    ref_raw=original[columns].to_numpy(float)
    ref=ref_raw/ref_raw.sum(axis=1,keepdims=True)
    cost=((ref[:,:,None]-theta[:,None,:])**2).mean(axis=0)
    original_order,new_order=linear_sum_assignment(cost)
    assert np.array_equal(original_order,np.arange(20))
    aligned=theta[:,new_order]
    weight_difference=aligned-ref_raw
    original_words_text=(ROOT/"original_topic_words.txt").read_text(encoding="utf-8")
    original_words={int(k):[s.strip() for s in " ".join(v.split()).split(",")]
                    for k,v in re.findall(r"Topic (\d+):\s*(.*?)(?=Topic \d+:|\Z)",original_words_text,re.S)}
    topic_comparisons=[]
    for j,k in enumerate(new_order):
        old=original_words[j+1];new=topwords[int(k)+1]
        topic_comparisons.append({"original_topic":j+1,"reconstructed_topic":int(k)+1,
             "weight_pearson":float(np.corrcoef(ref[:,j],aligned[:,j])[0,1]),
             "weight_rmse":float(np.sqrt(np.mean(weight_difference[:,j]**2))),
             "top20_shared_terms":len(set(old)&set(new)),"top20_order_identical":old==new,
             "original_top20":", ".join(old),"reconstructed_top20":", ".join(new)})
    pd.DataFrame(topic_comparisons).to_csv(out/"topic_comparison.csv",index=False)
    pd.DataFrame(np.corrcoef(ref.T,theta.T)[:20,20:],
                 index=[f"original_{j}" for j in range(1,21)],
                 columns=[f"new_{j}" for j in range(1,21)]).to_csv(out/"topic_correlation_matrix.csv")
    new_base=theta[benchmark_mask].mean(axis=0)
    new_base/=new_base.sum()
    old_base=ref[benchmark_mask].mean(axis=0)
    old_base/=old_base.sum()
    new_forward=(new_base[None,:]*(np.log(new_base)[None,:]-np.log(theta))).sum(axis=1)
    new_reverse=(theta*(np.log(theta)-np.log(new_base)[None,:])).sum(axis=1)
    write_json(out/"benchmark_vectors.json",{"reconstructed_topic_order":new_base.tolist(),
               "reconstructed_aligned_to_original":new_base[new_order].tolist(),
               "reference_recovered_mean":old_base.tolist(),"benchmark_speech_ids":sorted(benchmark_ids)})
    score_comparison=data[["num","date","bank","year","speakers"]].copy()
    score_comparison["benchmark_original"]=benchmark_mask.astype(int)
    for name,values in [("KL_base_to_row",new_forward),("KL_row_to_base",new_reverse)]:
        score_comparison[name+"_saved"]=original[name].to_numpy(float)
        score_comparison[name+"_reconstructed"]=values
        score_comparison[name+"_difference"]=values-original[name].to_numpy(float)
    score_comparison["core_cb_index_tfidf"]=original["core_cb_index_tfidf"].to_numpy(float)
    score_comparison.to_csv(out/"kl_score_comparison.csv",index=False)
    main_sample=original["bank"].isin(["fed","ecb","boe"]).to_numpy() & original["core_cb_index_tfidf"].ge(.20).to_numpy()
    assert int(main_sample.sum())==1655
    score_metrics=[]
    masks={"all_speeches":np.ones(len(data),dtype=bool),"main_1655":main_sample,
           "main_excluding_original_benchmark":main_sample & ~benchmark_mask}
    for bank in ["fed","ecb","boe"]:
        masks["main_"+bank]=main_sample & data["bank"].eq(bank).to_numpy()
    for sample,mask in masks.items():
        for name,values in [("KL_base_to_row",new_forward),("KL_row_to_base",new_reverse)]:
            a=original.loc[mask,name].to_numpy(float);b=values[mask];d=b-a
            score_metrics.append({"sample":sample,"direction":name,"n":int(mask.sum()),
                  "pearson":float(np.corrcoef(a,b)[0,1]),"spearman":float(spearmanr(a,b).statistic),
                  "rmse":float(np.sqrt(np.mean(d*d))),"max_absolute_difference":float(np.max(np.abs(d))),
                  "mean_difference":float(np.mean(d))})
    pd.DataFrame(score_metrics).to_csv(out/"kl_comparison_summary.csv",index=False)
    # Diagnostic only: the prior floor approximates document token counts when a topic has no allocated words.
    implied_old_count=.05/ref.min(axis=1)-1
    count_diagnostics=pd.DataFrame({"num":ids,"reconstructed_dtm_count":row_totals,
              "reference_floor_implied_count":implied_old_count,
              "difference_from_rounded_reference":row_totals-np.rint(implied_old_count)})
    count_diagnostics.to_csv(out/"token_count_diagnostic.csv",index=False)
    max_weight=float(np.abs(weight_difference).max())
    summary={"status":"completed","input":input_info,"environment":environment,
          "lda_parameters":model.get_params(),"vocabulary_size":len(features),
          "iterations":int(model.n_iter_),"fit_seconds":fit_seconds,
          "total_seconds":time.monotonic()-start,
          "topic_mapping_original_to_reconstructed":(new_order+1).tolist(),
          "mapping_is_identity":bool(np.array_equal(new_order,np.arange(20))),
          "weights_max_absolute_difference":max_weight,
          "weights_rmse":float(np.sqrt(np.mean(weight_difference**2))),
          "weights_absolute_difference_quantiles":dict(zip(["50%","90%","99%","100%"],np.quantile(np.abs(weight_difference),[.5,.9,.99,1]).tolist())),
          "dominant_topic_agreement":float(np.mean(ref.argmax(axis=1)==aligned.argmax(axis=1))),
          "topics_with_identical_top20_order":sum(x["top20_order_identical"] for x in topic_comparisons),
          "topic_comparisons":topic_comparisons,"kl_metrics":score_metrics,
          "interpretation":"Numerical reconstruction achieved within exported precision tolerances."
             if max_weight<1e-6 and max(x["max_absolute_difference"] for x in score_metrics)<1e-4
             else "The specified model was fitted, but numerical reproduction of the saved outputs has not been established. Inspect differences before calling this a reproduced baseline.",
          "token_count_diagnostic_note":"A prior-floor approximation, not an independent observation of original token counts."}
    write_json(out/"reconstruction_summary.json",summary)
    status("completed",weights_max_absolute_difference=max_weight,
           top20_order_identical=summary["topics_with_identical_top20_order"],
           interpretation=summary["interpretation"])
if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print(f"RECONSTRUCTION STOPPED: {type(exc).__name__}: {exc}",file=sys.stderr,flush=True)
        raise
