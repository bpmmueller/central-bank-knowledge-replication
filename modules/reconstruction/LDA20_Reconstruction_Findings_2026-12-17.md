# Original 20-topic specification: reconstruction findings

17 December 2026

The original 20-topic, seed-42 specification now runs end to end on the supplied corpus. It produces KL scores strongly associated with the saved scores and preserves the central pooled period association. It does **not** numerically reproduce the historical topic weights. This is a documented reconstruction using the recovered specification and current software, not a recovered original fitted model.

## What was run

- All 4,977 speeches in the original first-sheet order from Full consolidated speeches 20251221.xlsx; no policy-content filtering during topic estimation.
- Original preprocessing extracted from Code topic modelling 20251222.docx, including its phrase order and concatenated stopword literals.
- CountVectorizer(max_df=0.95, min_df=2, max_features=1000).
- LatentDirichletAllocation(n_components=20, random_state=42), other installed defaults: batch learning, ten iterations, symmetric priors of 1/20. Fitting is followed by a separate transform, as in the supplied code.
- The recovered **102-speech benchmark roster**, which reproduces the saved historical benchmark mean. The workbook's 104 current type flags were not substituted.
- Arithmetic mean of benchmark topic distributions; natural-log KL in both directions. The paper's main dependent variable is KL(benchmark || speech).
- The original 0.20 policy-content threshold and original controls remain fixed for the regression comparisons.

The run processed the texts, fitted the model, produced document-topic weights and completed comparisons in about 6.7 minutes. Fitting itself took 51 seconds.

## Agreement with the saved outputs

| Sample | Speeches | Main KL Pearson correlation | Main KL rank correlation | Main KL RMSE |
|---|---:|---:|---:|---:|
| Entire corpus | 4,977 | 0.954 | 0.946 | 0.485 |
| Main policy-speech sample | 1,655 | 0.940 | 0.940 | 0.553 |
| Main sample excluding original benchmark texts | 1,616 | 0.939 | 0.939 | 0.557 |
| Federal Reserve, main sample | 500 | 0.909 | 0.899 | 0.615 |
| ECB, main sample | 785 | 0.932 | 0.930 | 0.554 |
| Bank of England, main sample | 370 | 0.946 | 0.924 | 0.455 |

Distances and errors are in natural-log units. The reverse direction, KL(speech || benchmark), has a main-sample Pearson correlation of 0.977 and rank correlation of 0.979. That greater agreement is not a reason to switch the paper's dependent variable.

The best one-to-one topic matching retains the original topic numbers. Dominant-topic assignments agree for 82.66% of speeches. Topic 8, the main component of the uncertainty-oriented benchmark, has a weight correlation of 0.994. However, some topics differ substantially: weight correlations are 0.332 for Topic 3 and 0.453 for Topic 5. No topic has an identical ordering of all twenty leading words. Across all document-topic cells, RMSE is 0.0464 and the maximum absolute weight difference is 0.9803.

These differences exceed rounding error. Strong KL correlations must not be described as exact reproduction.

## Do the corrected period results survive?

The following models use the same fixed samples and controls as the prior corrected analysis. All include speaker fixed effects. Adjusted models additionally include chair-at-speech and the two meeting-proximity controls; unidentified controls are omitted. Standard errors are clustered by speaker, with the same CR1 correction and t(G-1) confidence intervals. These broad before/after models do not include year effects.

| Model | Speeches | Saved KL: post-2008 coefficient [95% CI] | Reconstructed KL: coefficient [95% CI] |
|---|---:|---:|---:|
| Main pooled, adjusted | 1,655 | 0.727 [0.520, 0.933] | 0.675 [0.408, 0.942] |
| Federal Reserve, adjusted | 500 | 0.756 [0.504, 1.007] | 0.902 [0.720, 1.085] |
| ECB, adjusted | 785 | 0.720 [0.401, 1.039] | 0.590 [0.193, 0.986] |
| Bank of England, adjusted | 370 | 0.686 [0.116, 1.256] | 0.612 [-0.078, 1.302] |
| Revised Table 2, unadjusted | 453 | 0.745 [0.523, 0.967] | 0.680 [0.390, 0.969] |
| Revised Table 2, adjusted | 453 | 0.705 [0.477, 0.933] | 0.648 [0.361, 0.935] |

The date cutoff is 15 September 2008. The main sample has 99 speaker units, but only 17 speakers span the cutoff; bank-specific counts of such speakers are three, six and eight. Table 2 restricts the sample to those 17 speakers. It is a within-speaker period comparison, not a causal difference-in-differences estimate.

The central pooled association and the revised Table 2 result persist. Bank-specific magnitudes change, and the Bank of England confidence interval now includes zero (p=0.081). It would be inaccurate to claim that every bank-specific inference is unchanged.

Positive coefficients mean greater distance from the uncertainty-oriented benchmark. They do not establish increased hubris, overconfidence or a change in private beliefs.

## What explains the imperfect reproduction?

The cause remains unresolved. The supplied inputs contain the historical output weights and top words, but not the original fitted estimator, document-term matrix, complete vocabulary or software/resource snapshot.

The current run uses Python 3.14.6, scikit-learn 1.9.0, NLTK 3.10.0, NumPy 2.4.6 and SciPy 1.18.0. These are recorded contemporary versions, not verified December 2025 versions. The local Anaconda history begins in July 2026 and does not recover the earlier environment.

An approximate diagnostic inferring old document word counts from the topic prior floor agrees exactly after rounding for 4,231 of 4,977 texts. Most differences are small (the 1st and 99th percentiles are -1 and +3 words). This suggests close but not necessarily identical inputs to estimation; it cannot distinguish corpus, vocabulary, tokenizer or numerical-library differences. It is not a recovered historical document-term matrix.

No seeds, preprocessing choices or parameters were searched to improve agreement.

## Implications for the revision

1. Retain the saved historical scores for the existing analysis. Archive them as reference outputs; do not silently replace them with the reconstructed scores.
2. Use this documented reconstruction as the starting point for the limited topic-count, seed and benchmark sensitivity exercise. Compare every alternative on fixed samples, alongside both the saved and reconstructed 20-topic results.
3. Report the distinction between reproducing the analysis from archived topic weights and regenerating those weights from raw text. The latter remains approximate.
4. Keep the narrow interpretation of KL as distance from an uncertainty-oriented benchmark. This reconstruction does not resolve the construct-validation concern by itself.
5. Treat the bank-specific results cautiously, particularly the Bank of England result.

The planned 15/20/25-topic, two-seed exercise and alternative benchmarks have **not** yet been run. This one reconstruction provides preliminary supporting evidence for the pooled association, not completion of the reviewer's sensitivity request.

## Files, checks and limitations

The accompanying archive contains the unchanged source workbook, source-code extract, runnable scripts, fixed benchmark roster, historical reference scores, regression reference inputs, language resources, fitted model/vectorizer, document-term matrix, processed-text cache, topic weights, KL comparisons, regression comparisons, software record and SHA-256 manifest. No manuscript or original data file was overwritten.

Checks passed for all 4,977 positive, normalized topic distributions, readable compressed text cache, dimensions and source-code syntax. Old-outcome regression coefficients, standard errors and confidence intervals reproduce the prior corrected comparisons to within 1e-9.

The supplied workbook still has 88 texts at Excel's 32,767-character limit (45 in the main sample and nine in the benchmark). These were preserved for the baseline; source-completeness checks remain separate. The selected benchmark has 39 texts in the main sample, which explains the common evaluation sample of 1,616 after exclusion.

This is an intermediate private replication package. The final GitHub repository, complete manuscript revision and response letter remain to be assembled.
