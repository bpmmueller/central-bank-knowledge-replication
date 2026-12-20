"""Reproduce the manuscript analyses from archived inputs in a new run directory."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, json, os, shutil, subprocess, sys, time
for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[name]="1"
ROOT=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",type=Path,default=None)
    ap.add_argument("--refit-topics",action="store_true",help="Also refit all six LDA models; slower.")
    ap.add_argument("--raw-text",action="store_true",help="Rebuild the DTM and 20-topic reconstruction from the supplied workbook; implies --refit-topics.")
    args=ap.parse_args()
    manifest=json.loads((ROOT/"MANIFEST_SHA256.json").read_text(encoding="utf-8"))
    for name,entry in manifest.items():
        p=ROOT/name
        if not p.is_file() or digest(p)!=entry["sha256"]:raise RuntimeError("Missing or changed package file: "+name)
    out=(args.output or ROOT/"_runs"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")).resolve()
    if out==ROOT or ROOT in out.parents and "_runs" not in out.relative_to(ROOT).parts:
        raise ValueError("Choose a new directory under _runs, or outside the package.")
    out.mkdir(parents=True,exist_ok=False)
    shutil.copytree(ROOT/"modules",out/"modules")
    shutil.copytree(ROOT/"data",out/"data")
    stages=[];started=time.monotonic()
    def execute(label,script,*arguments):
        t=time.monotonic()
        print(label,flush=True)
        with (out/(label+".log")).open("w",encoding="utf-8") as log:
            p=subprocess.run([sys.executable,"-B","-u","-X","utf8",str(script),*map(str,arguments)],
                             cwd=script.parent,stdout=log,stderr=subprocess.STDOUT)
        if p.returncode:
            raise RuntimeError(label+" failed; see "+str(out/(label+".log")))
        stages.append({"stage":label,"elapsed_seconds":round(time.monotonic()-t,2)})
    M=out/"modules"
    execute("01_selection",M/"selection/analyze_selection.py")
    execute("02_table2",M/"table2/estimate_table2.py")
    execute("03_supplementary",M/"supplementary/estimate_supplementary_chair.py")
    execute("04_manuscript",M/"manuscript/prepare_methods_results.py")
    execute("05_figure2",M/"manuscript/plot_figure2.py")
    execute("06_figure3",M/"manuscript/plot_figure3.py")
    execute("07_historical_figures",M/"manuscript/redraw_historical_figures.py")
    V=M/"validation";VO=V/"reproduced"
    VO.mkdir()
    for n in ["claude_originals_receipt.json","second_ai_ratings_lock.json"]:
        shutil.copyfile(V/"Validation_Results_2026-12-04"/n,VO/n)
    execute("08_validation",V/"Validation_Results_2026-12-04/analyze_validation.py",V,VO)
    execute("09_validation_diagnostics",V/"Validation_Results_2026-12-04/supplementary_checks.py",V,VO)
    S=M/"topic_sensitivity";(S/"results").mkdir()
    if args.raw_text:
        rec=M/"reconstruction"
        execute("10_raw_reconstruction",rec/"run_reconstruction.py","--input",rec/"input/Full consolidated speeches 20251221.xlsx","--output",rec/"reproduced")
        execute("11_reconstruction_regressions",rec/"compare_reconstructed_regressions.py","--output",rec/"reproduced")
        import numpy as np
        from scipy.sparse import load_npz
        old=load_npz(rec/"results_2026-12-17/document_term_matrix.npz")
        new=load_npz(rec/"reproduced/document_term_matrix.npz")
        assert old.shape==new.shape and (old!=new).nnz==0,"Reconstructed DTM differs"
        assert np.allclose(np.load(rec/"reproduced/document_topic_weights.npy"),np.load(rec/"results_2026-12-17/document_topic_weights.npy"),atol=1e-10,rtol=1e-10)
        for src,dst in [("document_topic_weights.npy","document_topic_weights.npy"),("topic_word_components.npy","topic_word_components.npy"),("lda20_seed42.joblib","lda_model.joblib")]:
            shutil.copyfile(rec/"reproduced"/src,S/"models/k20_seed42"/dst)
    if args.refit_topics or args.raw_text:
        execute("12_refit_topic_models",S/"refit_all_models.py",*(["--skip-k20-seed42"] if args.raw_text else []))
    execute("13_topic_benchmark_sensitivity",S/"run_sensitivity.py")
    execute("14_sensitivity_tables",S/"write_sensitivity_tables.py")
    execute("15_historical_score_audit",M/"manuscript/audit_archived_scores.py")
    execute("16_compare_reference",ROOT/"tools/compare_reference.py",out)
    receipt={"status":"PASS","stages":stages,"elapsed_seconds":round(time.monotonic()-started,2),
             "mode":"raw text and refit" if args.raw_text else ("refit from archived DTM" if args.refit_topics else "archived-score and fitted-model replay"),
             "limitations":"See REPLICATION_SCOPE.md; frozen historical filter and meeting indicators are inputs.",
             "output":str(out),"python":sys.version}
    (out/"run_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
