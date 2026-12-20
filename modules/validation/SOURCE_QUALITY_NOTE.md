# Source-quality screening for the larger validation

Prepared 1 December 2026, before any new ratings.

The final sample comprises 54 new speeches, with 18 from each bank and three from each of 18 bank-period-score cells. Each candidate was reviewed without showing its index value or score band. Replacements followed the already shuffled reserve list for the same cell.

## What the checks found

Of the initial 18 Bank of England candidates, 12 omitted substantive material present in the official source. Checking successive reserves brought the total to 29 exclusions among 47 Bank of England candidates inspected. This is a result for the screened candidates, not an estimated corpus-wide truncation rate. Many supplied texts stop around page 10, sometimes before the end of the same page. Missing conclusions can contain material relevant to either rating dimension.

Every exclusion is recorded in Coordinator_DO_NOT_UPLOAD/quality_decisions.json with an official source URL and a reason. The original draw and reserve queues remain intact. The selection history is retained separately in screened_selection_DO_NOT_OPEN.json.

All 18 retained Bank of England texts have an official substantive-ending check. Two ECB cases also received official checks; the other 34 Fed/ECB texts received screening of their supplied beginnings and endings. These checks do not certify every word or all internal passages against official originals.

Two retained texts have additional flags: one is explicitly published as main remarks, and another contains the complete substantive speech but only part of its appended figures. The planned secondary analysis excludes these flagged records. Missing chart images, omitted references, extraction noise, and author/date clues are general limitations of the supplied corpus.

## Implication for the paper

The validation is restricted to usable supplied texts. A successful result would not establish that truncated texts in the regression corpus yield valid whole-speech measurements. Before finalizing the revision we should inspect the original extraction code and, where possible, the texts actually used to fit the topic model and compute the index. That will establish whether the truncation arose in the analysis inputs or in an intermediate/export file. We have not yet established that distinction.

The current exercise does not repair the original index or replace the regression data. If the actual model inputs are incomplete, the appropriate correction or sensitivity analysis remains a separate decision. Report this limitation rather than implying the larger validation fixes it.

## Reproducibility and interpretation

Selection seeds, eligibility restrictions, source hashes, the fixed rating rubric and analysis plan are recorded in protocol_v2.md and sampling_metadata.json. Initial and final locks record SHA-256 hashes and timestamps; no public preregistration is claimed.

The design excludes benchmark and pilot speeches and normalized duplicates, texts below 500 words and potential Excel-cell-cap truncations. Equal sampling across score terciles changes the corpus composition. Results describe this supplementary validation design, not population prevalence or predictive accuracy across all speeches.

No new speech ratings or validation statistics have been produced in this folder yet.
