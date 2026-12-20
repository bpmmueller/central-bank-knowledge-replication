# Data dictionary and joins

## Primary identifiers

`num` is the unique corpus row identifier (1–4,977), in the unchanged workbook order. Join text, historical scores, benchmark membership and topic-model outputs on this field. Do not join on speaker name alone. In the workbook the name column is `speakers`; in analytical files it is `speaker`.

`bank` uses `fed`, `ecb`, `boe`, `rba`, `rbnz` and `canada`. ECB-labelled records include the European Monetary Institute before June 1998. A jointly authored speech is one recorded speaker unit. Recorded speaker units are not necessarily unique natural persons in the full corpus.

## Variables used by the revised regressions

| Variable | Definition |
| --- | --- |
| `date` | Integer YYYYMMDD speech date |
| `year` | Calendar year |
| `KL_base_to_row` | Archived natural-log KL(benchmark || speech), in nats; the paper's main outcome |
| `KL_row_to_base` | Reverse direction, supplied for documentation |
| `Topic_1` … `Topic_20` | Rounded historical topic probabilities; historical topic labels are in data/topic_labels.json |
| `core_cb_index_tfidf` | Archived normalized policy-content score; original implementation remains unrecovered |
| `post20080915` | 1 on/after 15 September 2008; 0 before |
| `female` | Archived female indicator (0/1), constant within recorded speaker in the main sample |
| `phdecon` | Archived economics-PhD indicator (0/1), constant within recorded speaker in the main sample |
| `chair` | Historical chair classification, retained for comparison; not the revised date-specific variable |
| `chair_at_speech` | 1 while speaker held Fed Chair, ECB President (or EMI presidency), or BoE Governor office on that date |
| `pre_meeting_7d` | Archived indicator for a speech within seven days before a policy meeting |
| `post_meeting_7d` | Archived indicator for a speech within seven days after a policy meeting |
| `retained_020` | 1 when archived policy-content score >=0.20; equality is included at stored three-decimal precision |
| `emi_predecessor` | ECB-labelled observation dated before 1 June 1998 |
| `joint_speech` | Recorded speaker string includes a comma, identifying the joint-author unit |
| `period` | “pre” or “post”, relative to the same cutoff |

The snapshot also preserves legacy columns (alternative period dummies, original IDs, experience, main-topic indicators and core_cb_index). They are not substituted for the variables above and are not used by the revised primary specifications.

The one entirely blank terminal record in `source_read_snapshot.csv` is asserted and removed. Other analytical missing values are not imputed. Required regression variables are complete for the three-bank corpus.

## Text and benchmark files

`modules/reconstruction/input/Full consolidated speeches 20251221.xlsx` has columns num, date, bank, year, type, speakers and text. The workbook's type flags are not the authoritative benchmark roster. Use `benchmark_membership.csv`, which lists 102 IDs. The original code, normalized text cache, DTM and vocabulary are included alongside the reconstruction.

NumPy topic-weight arrays use the workbook's row order; row zero is num=1. Reconstructed topic numbering is local to that fitted model and is not interchangeable with historical topic labels.

## AI ratings

`blind_id` ranges from S001 to S054. The coordinator score key maps this to num. The two outcomes are `epistemic_acknowledgment_0_3` and `asserted_certainty_0_3`; both range from 0 to 3 and can independently be high. Complete definitions are in the rubric.

Merged results use Claude_A / ChatGPT_A for acknowledgment and Claude_B / ChatGPT_B for asserted certainty. “ChatGPT” is the historical analysis label for the second assessment stream, not a claim that an exact interface model identifier was recorded. Raw ratings preserve evidence quotations, paragraph references, source concerns and the rater's notes.

The supplied corpus URLs are incomplete. Source links are retained where present in benchmark examples, validation records and leadership tenures. No URL is inferred from an ambiguous title or speaker.
