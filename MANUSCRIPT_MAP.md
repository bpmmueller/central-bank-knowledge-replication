# Manuscript-to-code map

| Paper item | Executable stage | Main fresh output |
| --- | --- | --- |
| Table 1 | selection/analyze_selection.py; manuscript/prepare_methods_results.py | manuscript/Table1_Corrected.md |
| Table 2 | table2/estimate_table2.py | table2/table2_results.csv; leave_one_speaker_out.csv |
| Figure 1 | manuscript/redraw_historical_figures.py | manuscript/Figure1_Annual_Topic_Weights.csv; Figure1_Redrawn.png |
| Figure 2 | manuscript/plot_figure2.py | manuscript/Figure2_Benchmark_Distance.png; Figure2_Rolling_Means.csv |
| Figure 3 | manuscript/prepare_methods_results.py; plot_figure3.py | manuscript/Figure3_Year_Effects.csv and .png |
| Appendix A | supplied historical terms and labels | data/topic_labels.json; reconstruction/original_topic_words.txt |
| Appendix B | recovered benchmark membership and source workbook | reconstruction/benchmark_membership.csv |
| Table C1 | manuscript/prepare_methods_results.py | manuscript/Estimation_Sample_Summary.csv |
| Table C2 and selection diagnostics | selection/analyze_selection.py | selection/regression_results.csv and retention files |
| Figures C1/C2 | manuscript/redraw_historical_figures.py | explicitly specified redraws and fitted coordinates; original images in reference |
| Table D1 and diagnostics | validation/.../analyze_validation.py and supplementary_checks.py | validation/reproduced/validation_results.json and CSVs |
| Table E1 | supplementary/estimate_supplementary_chair.py | supplementary/supplementary_chair_results.csv |
| Table F1 | topic_sensitivity/run_sensitivity.py; write_sensitivity_tables.py | topic_sensitivity/Appendix_Sensitivity_Table.csv |
| Reconstruction audit | reconstruction/run_reconstruction.py; compare_reconstructed_regressions.py | fresh reconstruction_summary.json and regression_comparison.csv |

All output paths above are relative to the fresh run's modules folder, except supplied data/reference files. Original manuscript images are not silently overwritten by the redraws. The optional raw-text stage is used only when requested.
