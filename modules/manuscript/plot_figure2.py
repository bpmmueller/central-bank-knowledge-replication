import os
for k in ["OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"]: os.environ[k]="1"
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
O=Path(__file__).resolve().parent
B=O.parent
d=pd.read_csv(B/"selection/analysis_input_full.csv")
r=pd.read_csv(B/"reconstruction/reference_outputs.csv")
b=pd.read_csv(B/"reconstruction/benchmark_membership.csv")
d["dt"]=pd.to_datetime(d.date.astype(str),format="%Y%m%d")
r["dt"]=pd.to_datetime(r.date.astype(str),format="%Y%m%d")
bench=r[r.num.isin(b.num)].copy()
assert len(bench)==102
s=d[d.retained_020.eq(1)].copy()
fig,ax=plt.subplots(figsize=(9,4.8))
colors={"fed":"#c93231","ecb":"#285cb5","boe":"#a67c00"}
series=[]
for bank,label in [("fed","Fed"),("ecb","ECB"),("boe","BoE")]:
 g=s[s.bank.eq(bank)].sort_values(["dt","num"])
 ax.scatter(g.dt,g.KL_base_to_row,s=5,alpha=.50,color=colors[bank],linewidths=0)
 # Speech-weighted calendar-five-year mean, (t - 5 calendar years, t].
 daily=g.groupby("dt").KL_base_to_row.agg(["sum","count"])
 vals=[]
 for dt in daily.index:
  win=daily.loc[(daily.index>dt-pd.DateOffset(years=5))&(daily.index<=dt)]
  vals.append(win["sum"].sum()/win["count"].sum())
 ax.plot(daily.index,vals,lw=1.5,color=colors[bank],label=label)
 series.extend({"bank":bank,"date":str(t.date()),"rolling_mean":float(v)} for t,v in zip(daily.index,vals))
ax.scatter(bench.dt,bench.KL_base_to_row,s=10,color="#262626",alpha=.8,linewidths=0,label="Benchmark texts",zorder=4)
ax.axvline(pd.Timestamp("2008-09-15"),color=".35",ls="--",lw=.9)
ax.set_ylabel("KL distance from benchmark (nats)")
ax.set_xlabel("Speech date")
ax.xaxis.set_major_locator(mdates.YearLocator(4))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.legend(frameon=False,ncol=4,loc="upper left",fontsize=9)
ax.spines[["top","right"]].set_visible(False)
ax.tick_params(labelsize=9)
fig.tight_layout()
for ext in ["png","pdf","svg"]: fig.savefig(O/("Figure2_Benchmark_Distance."+ext),dpi=300,bbox_inches="tight")
pd.DataFrame(series).to_csv(O/"Figure2_Rolling_Means.csv",index=False)
print("Figure 2 redrawn from 1,655 archived scores; 102 benchmark overlays. Calendar-five-year rolling window recorded.")
