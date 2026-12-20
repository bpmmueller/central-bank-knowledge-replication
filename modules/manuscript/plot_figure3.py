import os
for k in ["OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"]: os.environ[k]="1"
from pathlib import Path
import pandas as pd,matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
v=pd.read_csv(D/"Figure3_Year_Effects.csv"); z=v[~v.reference]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"svg.fonttype":"none"})
fig,ax=plt.subplots(figsize=(9,4.7))
ax.axhline(0,color="#777777",lw=.8)
ax.axvline(2008+258/366,color="#9a9a9a",lw=.9,ls="--")
ax.errorbar(z.year,z.estimate,yerr=[z.estimate-z.ci_low,z.ci_high-z.estimate],fmt="o",color="#183b5b",ecolor="#54758b",markersize=4,capsize=2.8,lw=1.15,label="Year coefficient and 95% interval")
ax.plot([2007],[0],marker="s",markerfacecolor="white",markeredgecolor="#333333",markersize=5,linestyle="",label="2007 reference year")
ax.set(xlabel="Calendar year",ylabel="KL distance relative to 2007 (nats)",xlim=(1995,2025),ylim=(-1.65,1.85))
ax.set_xticks(list(range(1996,2025,2)));ax.tick_params(axis="x",rotation=45)
ax.text(2008.7,1.76,"15 Sep 2008",ha="center",va="top",fontsize=9,color="#555555")
ax.legend(loc="upper left",frameon=False,fontsize=9)
ax.grid(axis="y",color="#eeeeee",linewidth=.5);ax.set_axisbelow(True)
fig.tight_layout(pad=1)
for ext in ["png","pdf","svg"]:fig.savefig(D/("Figure3_Year_Effects."+ext),dpi=300,bbox_inches="tight")
print("Figure 3 saved in PNG, PDF and SVG.")
