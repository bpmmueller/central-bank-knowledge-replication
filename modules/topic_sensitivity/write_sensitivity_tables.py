"""Create complete compact tables from the finished, locked sensitivity exercise."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"results"
LABELS={"saved_original":"Saved original scores","k15_seed42":"15 topics, seed 42","k15_seed123":"15 topics, seed 123",
"k20_seed42":"20 topics, seed 42","k20_seed123":"20 topics, seed 123","k25_seed42":"25 topics, seed 42","k25_seed123":"25 topics, seed 123",
"benchmark_equal_bank_weights":"Equal bank weights","benchmark_leave_out_boe":"Omit Bank of England",
"benchmark_leave_out_canada":"Omit Bank of Canada","benchmark_leave_out_ecb":"Omit ECB",
"benchmark_leave_out_fed":"Omit Federal Reserve","benchmark_leave_out_rba":"Omit Reserve Bank of Australia",
"benchmark_leave_out_rbnz":"Omit Reserve Bank of New Zealand","benchmark_pre_crisis":"Pre-crisis benchmark"}
def cell(row):
    return f'{row["estimate"]:.3f} [{row["ci_low"]:.3f}, {row["ci_high"]:.3f}]'
def main():
    summary=json.loads((OUT/"sensitivity_summary.json").read_text(encoding="utf-8"))
    assert summary["status"]=="completed"
    reg=pd.read_csv(OUT/"regression_summary.csv")
    ranks=pd.read_csv(OUT/"score_comparisons.csv")
    defs=summary["variants"]
    rows=[];bankrows=[]
    for item in defs:
        key=item["variant"]
        rank=ranks[(ranks.variant==key)&(ranks["sample"]=="main")].iloc[0]
        pooled=reg[(reg.variant==key)&(reg.specification=="pooled_adjusted")].iloc[0]
        table2=reg[(reg.variant==key)&(reg.specification=="table2_adjusted")].iloc[0]
        rows.append({"variant":key,"specification":LABELS[key],"group":item["group"],"benchmark_n":item["benchmark_n"],
            "rank_correlation":rank.spearman_vs_saved,"pooled":cell(pooled),"table2":cell(table2),
            "pooled_estimate":pooled.estimate,"pooled_ci_low":pooled.ci_low,"pooled_ci_high":pooled.ci_high,
            "table2_estimate":table2.estimate,"table2_ci_low":table2.ci_low,"table2_ci_high":table2.ci_high,
            "pooled_standardized":pooled.standardized_estimate,
            "table2_standardized":table2.standardized_estimate})
        br={"variant":key,"specification":LABELS[key]}
        for bank in ["fed","ecb","boe"]:
            z=reg[(reg.variant==key)&(reg.specification==bank+"_adjusted")].iloc[0]
            br[bank]=cell(z)
        bankrows.append(br)
    table=pd.DataFrame(rows)
    table.to_csv(ROOT/"Appendix_Sensitivity_Table.csv",index=False)
    notes=("All comparisons use the same policy-content threshold (0.20) and exclude all original benchmark texts from evaluation. "
        "The pooled sample contains 1,616 speeches from 98 speaker units; the Table 2 sample contains 439 speeches from 17 speakers observed before and after 15 September 2008. "
        "Speaker counts are checked against the regression output below. "
        "Both reported regressions include speaker fixed effects, contemporaneous chair status and meeting-proximity controls, with absorbed controls omitted. "
        "Intervals use speaker-clustered CR1 standard errors and t(G-1). No year effects are included in these broad period comparisons. "
        "The outcome is natural-log KL(benchmark || speech). Rank correlations compare against the saved original scores on the common sample. "
        "Topic-model rows use the original 102-text benchmark; benchmark variants use the reconstructed 20-topic, seed-42 model. "
        "The pre-crisis benchmark contains texts dated before 15 September 2008 but uses full-period topics. "
        "These are descriptive period associations, not causal effects or measures of overconfidence.")
    pooled_g=int(reg[(reg.variant=="saved_original")&(reg.specification=="pooled_adjusted")].iloc[0].speakers)
    notes=notes.replace("98 speaker units",str(pooled_g)+" speaker units").replace("Speaker counts are checked against the regression output below. ","")
    md="# Topic-model and benchmark sensitivity\n\n"
    md+="| Specification | Benchmark texts | Rank correlation | Pooled coefficient [95% CI] | Table 2 coefficient [95% CI] |\n|---|---:|---:|---:|---:|\n"
    for row in rows:
        md+=f'| {row["specification"]} | {row["benchmark_n"]} | {row["rank_correlation"]:.3f} | {row["pooled"]} | {row["table2"]} |\n'
    md+="\n"+notes+"\n"
    (ROOT/"Appendix_Sensitivity_Table.md").write_text(md,encoding="utf-8")
    tex="\\begin{table}[htbp]\n\\centering\n\\small\n\\caption{Topic-model and benchmark sensitivity}\n\\label{tab:topic-benchmark-sensitivity}\n"
    tex+="\\begin{tabular}{lrrrr}\n\\toprule\nSpecification & Benchmark $N$ & Rank corr. & Pooled [95\\% CI] & Table 2 [95\\% CI] \\\\\n\\midrule\n"
    for row in rows:
        if row["variant"]=="benchmark_equal_bank_weights":tex+="\\midrule\n"
        tex+=f'{row["specification"]} & {row["benchmark_n"]} & {row["rank_correlation"]:.3f} & {row["pooled"]} & {row["table2"]} \\\\\n'
    tex+="\\bottomrule\n\\end{tabular}\n\\par\\smallskip\n\\begin{minipage}{\\textwidth}\\footnotesize\n"+notes.replace("95%","95\\%")+"\n\\end{minipage}\n\\end{table}\n"
    (ROOT/"Appendix_Sensitivity_Table.tex").write_text(tex,encoding="utf-8")
    bm="# Bank-specific period estimates\n\n"
    bm+="| Specification | Federal Reserve | ECB | Bank of England |\n|---|---:|---:|---:|\n"
    for row in bankrows:bm+=f'| {row["specification"]} | {row["fed"]} | {row["ecb"]} | {row["boe"]} |\n'
    bm+="\nCoefficients and 95% confidence intervals. The fixed bank samples contain 482, 778 and 356 speeches, respectively. "
    bm+="The same speaker effects, chair-at-speech, meeting controls and clustered inference are used as in the pooled adjusted model. No calendar-year effects. "
    bm+="Only three, six and eight speakers, respectively, span the cutoff; the estimates should not be treated as causal effects.\n"
    (ROOT/"Bank_Sensitivity_Table.md").write_text(bm,encoding="utf-8")
    print(table.to_string(index=False))
if __name__=="__main__":main()
