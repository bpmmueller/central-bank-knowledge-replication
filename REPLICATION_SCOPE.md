# Replication scope

This package reproduces the revised paper from its supplied analytical inputs. It does not claim that every historical scraping, classification and data-construction decision has been recovered.

| Stage | Included and reproducible | Qualification |
| --- | --- | --- |
| Speech corpus | The unchanged 4,977-row source workbook, row identifiers, dates, bank and speaker metadata, and supplied text | Corpus is an available collection, not a census. Original web-scraping programs and a complete URL inventory were not recovered. |
| Historical topic model | All exported 20-topic weights, topic labels and leading terms, benchmark membership and archived KL values | Original fitted estimator, vocabulary and December 2025 software environment were not recovered. Rounded exports only approximately recover stored KL. |
| Documented reconstruction | Raw-text preprocessing, exact language resources, vocabulary/DTM, fitted 20-topic model and run records | Reconstructed weights differ from historical weights. Main-sample KL correlation is about 0.940. Original scores remain the main outcome. |
| Policy-content filter | All archived scores, exact >=0.20 selection rule, IDs and alternative thresholds | The original TF-IDF keyword list, normalization implementation and fitted transformation were not recovered. The package does not invent replacements. |
| Speaker traits and meetings | Archived gender, economics-PhD and meeting-proximity indicators used in the estimates | Original coding sources for all speaker traits and original meeting-calendar construction files were not recovered. |
| Chair status | Leadership tenures with source URLs, deterministic date/name classification and revised indicators | The small set of transitions limits within-speaker interpretation; see the paper. |
| Main regressions | Speaker effects, meeting controls, date-specific chair status, CR1 clustering, confidence intervals, restricted samples and influence checks | Period associations are descriptive. Inference is conditional on archived text measures. |
| AI validation | Exact frozen packets, rubric, both observed rating streams, lock records, matching key and statistics | Rerunning statistics is deterministic; obtaining identical new AI judgments is not promised. Interface model identifiers/settings were incompletely recorded. |
| Topic sensitivity | 15/20/25 topics, seeds 42/123, six fitted models, eight benchmark alternatives, scores and 90 regressions | Full-period topic training; pre-cutoff benchmark does not mean pre-cutoff model training. |
| Figures 2 and 3 | Current plotting code and all numerical inputs | Font/layout details can vary by plotting-library version. |
| Figure 1 and Figures C1/C2 | Original manuscript images, all input observations, annual topic means and explicitly specified redraw code | Historical plotting code/settings were not recovered. Redraws are not claimed pixel-identical. C1 redraw uses LOWESS frac=2/3, it=3, delta=0; C2 uses separate linear fits around 15 September 2008. They do not replace manuscript images automatically. |
| Appendix A/B examples | Topic terms and complete benchmark roster; example source texts are in the supplied corpus | Qualitative examples are not independent validation. |

## Frozen input conventions

The three-bank corpus contains 4,946 records: Fed 1,767, ECB 2,220 and BoE 959. A further 31 records from Australia, New Zealand and Canada give 4,977 total. The manually selected benchmark contains 102 texts, using the recovered membership file, not the workbook's 104 current type flags. The paper's main sample has 1,655 speeches by 99 recorded speaker units; Table 2 has 453 speeches by 17 units.

Topic/benchmark sensitivity excludes every original benchmark text from evaluation, leaving 1,616 observations in the main common sample and 439 in the restricted sample. These are different samples from Tables 1 and 2.

Eighty-eight supplied texts reach Excel's 32,767-character cap. They remain unchanged. Exact duplicate texts and the ECB predecessor observations are documented in the corpus audit. No silent text repair, deduplication or replacement was made for this release.

The historical score snapshot was recovered as parsed tabular data, rather than a byte-identical transfer of the original Stata input CSV. It reproduces the approved analytical observations and scores. The source workbook is included unchanged, with its SHA-256 digest.

## Scope of the executable checks

The default run refits the regressions and recomputes validation statistics and all sensitivity scores/regressions. It uses archived fitted topic models, checking parameters, input hashes and a model-transform comparison. The optional flags refit those models and/or rebuild the raw-text stage. Reference tables are comparison targets, never substituted for fresh regression output.

The frozen validation sampling decisions, reserve order and historical sampling scripts are documented in provenance. The default run uses the observed 54-text sample; it does not redraw it or generate new AI assessments.

This release is a replication package for reported analyses with documented upstream gaps. Describing it as an exact end-to-end recovery of the original research pipeline would overstate its coverage.
