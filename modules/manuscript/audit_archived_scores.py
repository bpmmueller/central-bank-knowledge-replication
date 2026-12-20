"""Audit KL reconstruction from rounded historical topic exports."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
O=Path(__file__).resolve().parent;M=O.parent
d=pd.read_csv(M/"reconstruction/reference_outputs.csv")
bench=pd.read_csv(M/"reconstruction/benchmark_membership.csv")
p=d[[f"Topic_{j}" for j in range(1,21)]].to_numpy(float)
assert (p>0).all()
# Exported probabilities have finite rounding; normalize before recomputing.
p=p/p.sum(axis=1,keepdims=True)
q=p[d.num.isin(bench.num)].mean(axis=0);q=q/q.sum()
computed=np.sum(q*(np.log(q)-np.log(p)),axis=1)
difference=computed-d.KL_base_to_row.to_numpy(float)
pd.DataFrame({"num":d.num,"archived_kl":d.KL_base_to_row,"recomputed_kl":computed,"difference":difference}).to_csv(O/"Historical_KL_Rounding_Audit.csv",index=False)
result={"benchmark_n":len(bench),"corpus_n":len(d),"logarithm":"natural","direction":"benchmark || speech","maximum_absolute_difference":float(abs(difference).max()),"mean_absolute_difference":float(abs(difference).mean()),"main_scores":"Archived values remain the regression inputs; recomputation from rounded weights is an audit, not a substitution."}
(O/"Historical_KL_Rounding_Audit.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result,indent=2))
