"""Redraw descriptive figures from archived scores; original images are also supplied."""
import os
for k in ["OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"]:os.environ[k]="1"
from pathlib import Path
import json,warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from statsmodels.nonparametric.smoothers_lowess import lowess
O=Path(__file__).resolve().parent;M=O.parent;R=M.parent
d=pd.read_csv(M/"reconstruction/reference_outputs.csv")
topics=[f"Topic_{i}" for i in range(1,21)]
labels=json.loads((R/"data/topic_labels.json").read_text(encoding="utf-8"))
annual=d[d.bank.isin(["fed","boe","ecb"])].groupby(["bank","year"])[topics].mean().reset_index()
annual.to_csv(O/"Figure1_Annual_Topic_Weights.csv",index=False)
colors=list(plt.get_cmap("tab20").colors[::2])+list(plt.get_cmap("tab20").colors[1::2])
fig,axes=plt.subplots(3,1,figsize=(10,11),sharex=True)
for ax,bank in zip(axes,["fed","boe","ecb"]):
    a=annual[annual.bank.eq(bank)].sort_values("year")
    ax.stackplot(a.year,a[topics].to_numpy().T,colors=colors,labels=[x["label"] for x in labels])
    ax.axvline(2008,color=".3",lw=.8,ls="--");ax.set(ylim=(0,1),ylabel="Mean topic weight")
    ax.text(.01,.95,bank.upper(),transform=ax.transAxes,va="top")
axes[-1].set_xlabel("Calendar year")
fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",ncol=5,fontsize=8)
fig.subplots_adjust(bottom=.13,hspace=.13)
for ext in ["png","pdf"]:fig.savefig(O/("Figure1_Redrawn."+ext),dpi=220,bbox_inches="tight")
plt.close(fig)
# Display conventions are explicit; historical smoother code was not recovered.
# frac=2/3, three robust iterations, delta=0 (statsmodels defaults).
fig,ax=plt.subplots(figsize=(9,5))
palette={"boe":"#2878b8","canada":"#e58027","ecb":"#31a354","fed":"#e34a33","rba":"#9467bd","rbnz":"#8c564b"}
curve=[]
for bank,g in d.groupby("bank",sort=True):
    ax.scatter(g.core_cb_index_tfidf,g.KL_base_to_row,s=5,alpha=.35,color=palette[bank],label=bank.upper())
    if len(g)>=5 and g.core_cb_index_tfidf.nunique()>2:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",RuntimeWarning)
            z=lowess(g.KL_base_to_row,g.core_cb_index_tfidf,frac=2/3,it=3,delta=0)
        ax.plot(z[:,0],z[:,1],color=palette[bank],lw=1.4)
        curve.extend({"bank":bank,"policy_score":float(x),"kl_fit":float(y)} for x,y in z)
ax.axvline(.2,color=".4",ls="--",lw=.7);ax.set(xlabel="Archived policy-content score",ylabel="KL distance (nats)")
ax.legend(frameon=False,ncol=3,fontsize=8);fig.tight_layout()
for ext in ["png","pdf"]:fig.savefig(O/("FigureC1_Redrawn."+ext),dpi=220,bbox_inches="tight")
pd.DataFrame(curve).to_csv(O/"FigureC1_LOWESS_Coordinates.csv",index=False);plt.close(fig)
g=d[d.bank.isin(["fed","boe","ecb"])].copy()
g["dt"]=pd.to_datetime(g.date.astype(str),format="%Y%m%d")
fig,ax=plt.subplots(figsize=(10,5))
for bank,p in g.groupby("bank"):
    ax.scatter(p.dt,p.core_cb_index_tfidf,s=4,alpha=.45,color=palette[bank],label=bank.upper())
lines=[]
for before,ls in [(True,"-"),(False,"--")]:
    p=g[(g.date<20080915) if before else (g.date>=20080915)]
    x=(p.dt-pd.Timestamp("1990-01-01")).dt.days.to_numpy(float)
    b=np.linalg.lstsq(np.column_stack([np.ones(len(x)),x]),p.core_cb_index_tfidf.to_numpy(float),rcond=None)[0]
    xx=np.array([x.min(),x.max()]);yy=b[0]+b[1]*xx;tt=pd.Timestamp("1990-01-01")+pd.to_timedelta(xx,unit="D")
    ax.plot(tt,yy,color="black",ls=ls,lw=1.7,label="Pre-cutoff OLS" if before else "Post-cutoff OLS")
    lines.append({"period":"pre" if before else "post","intercept":b[0],"slope_per_day":b[1],"n":len(p),"cutoff":20080915})
ax.set(xlabel="Speech date",ylabel="Archived policy-content score");ax.legend(frameon=False,ncol=3,fontsize=8)
fig.tight_layout()
for ext in ["png","pdf"]:fig.savefig(O/("FigureC2_Redrawn."+ext),dpi=220,bbox_inches="tight")
pd.DataFrame(lines).to_csv(O/"FigureC2_OLS_Lines.csv",index=False);plt.close(fig)
print("Redrawn Figure 1 and Appendix C displays. Historical originals remain in reference/manuscript.")
