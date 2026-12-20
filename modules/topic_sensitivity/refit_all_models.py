"""Refit the declared six topic models from the archived DTM (no tuning)."""
import os
for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):os.environ[name]="1"
from pathlib import Path
import argparse,json,time
import numpy as np
import joblib
from scipy.sparse import load_npz
from sklearn.decomposition import LatentDirichletAllocation
R=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument("--skip-k20-seed42",action="store_true");args=ap.parse_args()
plan=json.loads((R/"analysis_plan.json").read_text(encoding="utf-8"))
x=load_npz(R/"inputs/document_term_matrix.npz")
for k in plan["topic_counts"]:
    for seed in plan["seeds"]:
        if args.skip_k20_seed42 and (k,seed)==(20,42):continue
        dest=R/"models"/f"k{k}_seed{seed}"
        expected=np.load(dest/"document_topic_weights.npy")
        tick=time.monotonic();print(f"Fitting K={k}, seed={seed}",flush=True)
        m=LatentDirichletAllocation(n_components=k,random_state=seed)
        m.fit(x);theta=m.transform(x)
        difference=float(np.max(np.abs(expected-theta)))
        assert np.allclose(expected,theta,atol=1e-10,rtol=1e-10),("Topic fit differs from archived model",k,seed,difference)
        np.save(dest/"document_topic_weights.npy",theta);np.save(dest/"topic_word_components.npy",m.components_)
        joblib.dump(m,dest/"lda_model.joblib",compress=3)
        (dest/"fit_record.json").write_text(json.dumps({"model":dest.name,"topics":k,"seed":seed,"reused":False,"fit_seconds":time.monotonic()-tick,"iterations":int(m.n_iter_),"replication_max_theta_difference":difference},indent=2),encoding="utf-8")
        print("Completed",dest.name,"max difference",difference,flush=True)
