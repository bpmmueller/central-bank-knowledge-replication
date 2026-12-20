"""Summarize all pre-specified variants without choosing a preferred result."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parent
def bounds(x):return [float(x.min()),float(x.max())]
def main():
    out=ROOT/"results"
    s=json.loads((out/"sensitivity_summary.json").read_text(encoding="utf-8"))
    assert s["status"]=="completed"
    definitions=pd.DataFrame(s["variants"])
    reg=pd.read_csv(out/"regression_summary.csv").merge(definitions[["variant","group"]],on="variant",validate="many_to_one")
    ranks=pd.read_csv(out/"score_comparisons.csv").merge(definitions[["variant","group"]],on="variant",validate="many_to_one")
    groups={}
    for group in ["reference","topic_model","benchmark"]:
        item={}
        rank=ranks[(ranks.group==group)&(ranks["sample"]=="main")]
        item["main_spearman_vs_saved"]=bounds(rank.spearman_vs_saved)
        item["main_spearman_vs_reconstructed20"]=bounds(rank.spearman_vs_reconstructed20)
        for spec in ["pooled_adjusted","table2_adjusted","fed_adjusted","ecb_adjusted","boe_adjusted"]:
            x=reg[(reg.group==group)&(reg.specification==spec)]
            item[spec]={"n_variants":len(x),"estimate_range":bounds(x.estimate),"standardized_estimate_range":bounds(x.standardized_estimate),
                "positive_estimates":int(x.estimate.gt(0).sum()),"ci_excludes_zero_positive":int(x.ci_low.gt(0).sum()),
                "minimum_ci_low":float(x.ci_low.min()),"maximum_ci_high":float(x.ci_high.max()),
                "nonpositive_or_uncertain":x[x.ci_low.le(0)][["variant","estimate","ci_low","ci_high","p"]].to_dict("records")}
        groups[group]=item
    (out/"report_statistics.json").write_text(json.dumps(groups,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(groups))
if __name__=="__main__":main()
