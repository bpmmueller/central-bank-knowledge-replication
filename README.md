# The Limits of Central Bankers' Knowledge
## Replication materials

Bernardo Mueller · EconomiA revision · 20 December 2026

This package supplies the speech corpus, archived analytical inputs, code, AI ratings, topic-model checkpoints and reference outputs used for the revised paper. The main outcome is **KL distance from an uncertainty-oriented benchmark**, not a direct measure of overconfidence.

Start with [REPLICATION_SCOPE.md](REPLICATION_SCOPE.md). Reported estimates are reproducible from the supplied archived scores and controls. The earlier topic model can be reconstructed approximately; that reconstruction is not substituted for the paper's original scores. The original policy-filter construction code and meeting-calendar construction files have not yet been recovered.

## Download and run

**[Download the complete replication package (v1.0.0, 80.2 MB)](https://github.com/bpmmueller/central-bank-knowledge-replication/releases/download/v1.0.0/Central_Bank_Replication_Package_2026-12-20.zip)** · [Release notes and versioned record](https://github.com/bpmmueller/central-bank-knowledge-replication/releases/tag/v1.0.0)

Download the complete ZIP attached to the repository's release and extract it into a short path, such as `C:\research\cb-replication`. The ZIP is self-contained, including large input files and fitted models. The GitHub source tree contains the documentation and code; the release ZIP additionally contains the data and model artifacts required to run it. Downloading only GitHub's automatic “Source code” ZIP is insufficient.

Use Python 3.14 with the versions recorded in `requirements.txt`. An isolated environment is recommended:

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run_all.py
```

On macOS/Linux use `.venv/bin/python` in place of `.venv\Scripts\python`. Dependencies must be installed once; the analyses themselves make no network or paid AI-service calls. Neither Stata nor a model-provider account is needed for the primary replication.

The default command creates a new timestamped folder under `_runs`, leaves the supplied inputs unchanged, and reproduces:

- Tables 1 and 2, the restricted speaker sample and leave-one-speaker-out estimates.
- The sample composition and policy-filter sensitivity checks in Appendix C.
- The two-stream AI-rating correlations, agreement and source-quality diagnostics in Appendix D.
- The supplementary bank/year-effects estimates in Appendix E.
- Figure 2, Figure 3 and the numerical inputs for the historical descriptive figures.
- The topic-count, seed and benchmark comparisons in Appendix F, using archived fitted models.

A successful run writes `run_receipt.json` and `verification_report.json` in its output directory. Each stage has its own log. The checks compare fresh estimates and tabulated results with archived reference files, using numerical tolerances of 1e-9.

To refit the six topic models from the archived document-term matrix:

```text
python run_all.py --refit-topics
```

To also rebuild the document-term matrix from the original workbook and refit the 20-topic reconstruction:

```text
python run_all.py --raw-text
```

The full refit can take tens of minutes. It deliberately uses one numerical thread per process and the recorded model specification. Strict checks fail if the fitted weights differ from the documented reconstruction; software-version differences should be investigated, not silently accepted.

An explicit fresh output directory is supported: `python run_all.py --output C:\research\cb-run-01`. Existing output directories are never overwritten. On Windows, keep paths short because the original validation packet filenames are long.

## Data and code organization

| Location | Contents |
| --- | --- |
| `modules/selection` | Historical full-score snapshot; corrected chair coding; filter comparisons and main regressions |
| `modules/table2` | Restricted-sample regressions and influence checks |
| `modules/supplementary` | Gender, PhD and contemporaneous chair associations without speaker effects |
| `modules/manuscript` | Table 1, annual-effects estimates, figures and archived-score audit |
| `modules/validation` | Frozen texts, rubric, observed ratings, matching key and statistics scripts |
| `modules/reconstruction` | Raw workbook, preprocessing, language resources, historical weights, benchmark roster and reconstruction |
| `modules/topic_sensitivity` | Fixed analysis plan, model grid, alternative benchmarks and comparisons |
| `data` | Leadership dates and historical topic labels |
| `reference` | Archived outputs against which a fresh run is checked |
| `provenance` | Corpus and topic audits, and historical validation sampling records |
| `tools` | Reference-comparison utility |
| `MANIFEST_SHA256.json` | File sizes and SHA-256 checksums for the complete package |

The common row key is `num`. Read [DATA_DICTIONARY.md](DATA_DICTIONARY.md) before merging files. Archived calibration and rating files are intentionally retained. Legacy names such as “DO_NOT_UPLOAD” refer to blinding during the completed rating exercise; the key is now supplied for replication. There is no completed human-rating exercise.

Stata do-files are included as supplementary translations of several regression specifications. Run them with the corresponding module directory as Stata's working directory; the selection module includes its required analytical .dta file. They were not executed in this release; the tested route is Python. The statistical routines verify both explicit speaker-dummy and within-transformation calculations.

For sources, rights and reproduction limits, see [RIGHTS_AND_SOURCES.md](RIGHTS_AND_SOURCES.md), [REPLICATION_SCOPE.md](REPLICATION_SCOPE.md) and the test record. Cite the release version as well as the paper.
