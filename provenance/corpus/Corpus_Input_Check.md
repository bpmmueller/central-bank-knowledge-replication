# Speech corpus input check
10 December 2026

The original XLSX is readable locally and is the preferred modeling input. The file-access obstacle reported in the earlier topic-model audit is resolved. No new topic models or sensitivity regressions have been estimated.

## Coverage and matching
Sheet1 contains 4,977 speech records, with unique IDs 1 through 4,977 in order, and no empty text cells. Columns are num, date, bank, year, type, speakers and text. The second worksheet is empty.

The IDs, dates, years and bank labels match the established regression-data snapshot. Thirteen records differ only in punctuation of Christopher J. Waller's name. Join by num, retaining the established regression identifiers and covariates.

Bank counts: BoE 959, Canada 14, ECB 2,220, Fed 1,767, RBA 9 and RBNZ 8. Text lengths range from 1,261 to 32,767 characters; the median is 18,036. A simple whitespace word count gives 14,066,734 words.

## Comparison of formats
- XLSX: authoritative source for the next baseline reconstruction; use Sheet1 and preserve row order and original text.
- Markdown: contains all 4,977 records. Metadata match the XLSX. All speech texts match after whitespace normalization and reversing the table's pipe/newline escaping. Of these, 873 also match exactly after reversing table escaping. The remaining 4,104 differ only in whitespace. It is a useful readable copy but does not restore content missing from the workbook.
- CSV: all 4,977 records have seven fields and sequential IDs when decoded using Latin-1 solely to inspect structure. It is not valid UTF-8. Strict Windows-1252 decoding stops after 1,123 parsed records on an undefined byte. Among those first 1,123 records, 184 texts already differ from the XLSX, including replacement of bullets and Greek/mathematical symbols by question marks. These are partial-comparison counts, not full-corpus totals. Do not use the CSV as a lossless text source.

## Existing source limitations
Eighty-eight texts are exactly 32,767 characters long (1.77% of the corpus). Several inspected endings stop in the middle of a sentence or word, consistent with truncation at Excel's cell limit. This limitation is already present in the XLSX and Markdown; it was not introduced only by the new CSV export.

Of these 88, 45 appear in the 1,655-speech main analysis sample (2.72%), and nine belong to the recovered 102-speech benchmark (8.82%). Counts overlap. By bank, the capped texts are BoE 21, Canada 3, Fed 61, RBA 2 and RBNZ 1. The audit JSON records IDs and sample endings. Length checks cannot establish completeness of every remaining text.

There are nine groups of exactly identical stored speech texts (19 records). Their identities are recorded in the JSON audit. This alone does not determine whether the records represent mistaken duplicates, repeated delivery, or another source issue. No records have been dropped or changed.

The workbook currently flags 104 speeches as type=1. This differs from the 102-speech membership that numerically reproduces the saved KL benchmark. Preserve the recovered benchmark_membership.csv for baseline reconstruction; do not redefine the benchmark from the workbook flags. The audit records the 20 IDs whose membership differs.

## Next step
Use the XLSX texts, recovered December 2025 preprocessing code, original row order, and separately frozen 102-speech benchmark roster for an initial 20-topic/seed-42 reconstruction. Compare its topic-word lists and document-topic weights with the saved outputs before proceeding to alternative topic counts and seeds.

For a faithful baseline, retain the stored texts as used historically and record the truncation flags. Any exclusion or restoration of capped texts would be a separately identified check, not a silent change to the baseline. The policy-relevance filter, regression sample and controls should remain fixed for the planned limited model comparison.

The archive contains the source-check scripts, per-speech text manifest, source hashes and detailed audit results. It does not duplicate or modify the three original source files.
