# Topic-model and benchmark input audit
Date: 10 December 2026

## Conclusion
The new December 2025 uploads identify a substantially better candidate for the final LDA pipeline and recover the benchmark actually used for the existing KL columns. The topic-model sensitivity exercise has NOT been run. End-to-end reproduction of the original LDA fit has NOT been established.

## Files and findings
- Code topic modelling 20251222.docx: complete Python pipeline in a Word document. Input is Full consolidated speeches 20251221.xlsx, column text, in the workbook's existing row order. It fits one joint 20-topic model with random_state=42.
- Topic words 20251222.docx: twenty saved topic-word lists, useful for checking a reconstructed baseline. Topic 8 includes monetary_policy, inflation, expectation, model, forecast and uncertainty.
- Topic_weights_with_KL_divergence 20251223.csv: 4,977 speech rows plus a synthetic num=0 benchmark row. The arithmetic mean of the 102 speech rows flagged type=1 reproduces the benchmark vector within 4.755e-10 in every component.
- Topic_weights_with_KL_divergence by type mean 20251223.csv: same topic weights and KL columns for every speech as the preceding file, but 20 different type flags, a different ordering, and additional summary/blank rows. Its currently flagged set does not reproduce the saved benchmark.
- The later Stata-ready consolidated data have 101 type=1 speeches and differ from the recovered original membership on 21 speech IDs. The additional difference is num=1752. These flags must not silently be used to redefine the baseline benchmark.
- Central_Bank_Core_Speech_Index_TFIDF.csv: upload is present (89,500,011 bytes), but its content could not be read and its download failed. Its columns, speech-text completeness, row order and relationship to the original modeling input remain unverified.
- The earlier Full consolidated speeches 20251221.csv contains only num, date, bank, year, type and speakers; it does not contain the text column.

## Recovered benchmark
102 speeches: BoE 24, Canada 14, ECB 16, Fed 31, RBA 9, RBNZ 8. Of these, 31 predate 15 September 2008: BoE 7, Canada 1, ECB 5, Fed 16, RBA 1, RBNZ 1.

The num=0 row is a calculated average, not a speech. Including it gives 103 rows flagged type=1 in the original topic-weight CSV. This is a possible explanation for a stated count of 103, not a verified account of how the manuscript count arose.

The separate benchmark_membership.csv freezes the 102 speech IDs from the file whose flagged mean reproduces the saved vector. The later membership differences are recorded without assuming whether they were intentional curation changes or editing errors.

## KL numerical verification
Normalize the saved 20-component benchmark and each speech vector to sum to one. Compute KL(base || speech) and KL(speech || base) with natural logarithms.

Across all 4,977 speech rows in both the topic-weight file and the existing Stata-data snapshot:
- Forward maximum absolute discrepancy: 4.6464742e-6; RMSE 6.9166518e-7.
- Reverse maximum absolute discrepancy: 1.9901543e-7; RMSE 2.6205609e-8.

This is a close numerical reconstruction, not bit-for-bit identity. Rounded exported weights and unspecified original epsilon handling prevent claiming exact reproduction. All exported speech components and benchmark components are positive. The natural-log reconstruction supports reporting units as nats; base-2 units would require rescaling. This log-base change alone cannot change coefficient signs or t statistics.

## Pipeline specified in the December 2025 code
1. Lowercase text and normalize listed UK/EU spellings to US spellings.
2. Replace predefined phrases with underscore tokens, matching lowercase phrases.
3. NLTK word_tokenize; remove tokens of length at most two and English/custom stopwords; WordNet lemmatization.
4. CountVectorizer(max_df=0.95, min_df=2, max_features=1000).
5. LatentDirichletAllocation(n_components=20, random_state=42); other estimator settings are left to package defaults.
6. Transform all documents and export topic weights, without speech IDs, to Excel.

Package versions, NLTK resource versions, fitted vocabulary/model and executable KL/filter code are not provided by this document. The absence of IDs in the original weight export makes verification of input row order important.

Two minor code details should be preserved in a faithful baseline and documented before any separate cleanup: missing commas concatenate the stopword strings 2019/2020 and 2011/2012; some shorter predefined phrases precede overlapping longer phrases. Do not silently repair preprocessing while calling a fit a reproduction.

## Limited sensitivity design proposed
- First reproduce the 20-topic, seed-42 fit using the recovered pipeline and complete text corpus; compare saved topic-word lists and document weights, allowing for topic-label permutations when necessary.
- Preserve the existing policy-relevance scores, threshold of 0.20, controls and regression specification.
- Freeze the recovered benchmark membership separately from later type flags.
- Benchmark variations can use the existing topic matrix: leave each source bank out; equal bank weighting; pre-15-September-2008 benchmark. The pre-crisis set has only one speech from each of Canada, RBA and RBNZ, which should be disclosed.
- Compare benchmark variants on a common evaluation sample excluding all original benchmark speeches, with the original benchmark rerun on that same sample.
- For the limited model exercise, use 15, 20 and 25 topics with two predetermined seeds (including the original seed 42). Report all fits, rank correlations and standardized regression coefficients with uncertainty intervals.
- A pre-crisis benchmark within a model trained on all years is not an out-of-sample/pre-crisis-trained model.
- These checks assess stability of distance from an uncertainty-oriented benchmark; they do not establish a measure of hubris or overconfidence.

## Remaining practical requirements
Obtain readable access to the complete modeling texts, verify their order and IDs against the topic-weight export, and set up recorded sklearn/NLTK/scipy versions/resources. These packages are absent from the inspected Python environment. The exact TF-IDF filter construction remains necessary for final full replication, but holding the existing scores fixed is sufficient for this limited LDA sensitivity design.

No new LDA models or benchmark-sensitivity regressions were estimated during this input audit.
