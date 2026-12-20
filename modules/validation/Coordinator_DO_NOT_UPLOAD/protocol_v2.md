# Larger validation protocol v2
Fixed before drawing the new sample, 1 December 2026.

## Scope and rating outcomes
Assess the existing KL_base_to_row index against two separately recorded 0-3 dimensions: epistemic acknowledgment (expected negative association) and asserted certainty (expected positive association). This is a supplementary text-based validation exercise using two language models, with an optional small author audit. It does not establish private beliefs, unjustified confidence, causality, or corpus-wide predictive accuracy.

Use the original pilot definitions without changing scale thresholds:
A0: No explicit acknowledgment of limits to knowledge, models, data, causal understanding or prediction. Mentioning economic risk or uncertain outcomes alone does not qualify.
A1: Brief or formulaic acknowledgment without developed implications.
A2: Substantive discussion of specific limitations, with at least one implication for interpretation, forecasts or policy.
A3: Sustained or central discussion of epistemic limitations, with developed implications for learning, alternative explanations, scenarios or policy judgment.
B0: No substantial predictive, explanatory or policy-efficacy claims to assess.
B1: Substantial claims predominantly qualified, conditional or explicitly open to revision.
B2: Some strong unqualified predictive, causal or policy-efficacy claims; no general claim of reliability/control is necessary.
B3: Repeated categorical certainty, or explicit claims that relevant uncertainty is resolved or that models/policy can reliably control outcomes.

Agreed clarification, added verbatim before the new round:
"Do not reduce acknowledgment solely because the speech also makes confident claims. Assess the extent and development of the acknowledged limitations separately."

Both dimensions can be high. Distinguish endorsed claims from rejected objections; model assumptions from claims of personal knowledge; and epistemic limitations from limits to policy capacity. Neither dimension is evaluated using later economic outcomes. Preserve all pilot labels unchanged. Full-text reading, paragraph-located quotations, counterevidence and short explanations are required. Missing/inaccessible material is not coded as zero. Source concerns are reported explicitly; absent a closing section is not in itself proof of truncation.

## Sampling frame
Use the historical policy sample: threebanks==1 and core_cb_index_tfidf>=0.200 as recorded, reproducing the earlier 1,655-observation convention. The >= convention addresses the previously documented Stata float/CSV boundary issue.

Exclude the union of all identifiable benchmark IDs using all four supplied source files, plus all twelve pilot speeches. Exclude exact normalized-text duplicates of benchmark/pilot texts. Deduplicate other eligible texts by normalized text, keeping the lowest num ID. All joins must agree on normalized speaker, bank and date.

Require at least 500 whitespace-delimited words, nonempty text, and fewer than 32,767 characters (exclude potential Excel-cell-cap truncations). There is no 3,500-word upper limit for this larger AI-assisted round. This still restricts the target population to readable supplied texts below the character limit; it is not a representative sample of every speech in the paper.

Within each of six bank-period strata (Fed, ECB, BoE; before/after 2008-09-15), compute KL terciles using numpy quantile at 1/3 and 2/3. Assign lower if <=q1, middle if >q1 and <=q2, upper if >q2. Draw three speeches without replacement in each of the 18 cells, for 54 total. Sort input IDs before randomization; use Python random seed 2026120154. Shuffle each cell's full candidate list once; retain the remaining order as reserves.

This round is not matched on dominant topic: unlike the pilot, it samples the full low/middle/high score range within bank-period groups. Dominant topic is retained for later diagnostic inspection only. Topic/genre confounding remains an open question.

## Quality screening and replacements
Review selected supplied texts with index values/bands concealed. Check title/start/end and obvious formatting problems; compare suspected truncation or mismatched identity with official sources. All BoE selected texts receive source-end checks where accessible because a substantive truncation was confirmed in the pilot's supplied workbook. Do not infer missing material solely from absent formal conclusions.
Log the actual scope of checks and unresolved cases. Screening does not certify every word against an official original.

Reject only confirmed missing substantive text, wrong speech/metadata, or material corruption preventing full assessment. Do not reject because of topic, stance, apparent score, lack of epistemic content, or expected results. Replace a rejected candidate with the next unused reserve in its original sampling cell. The replacement inherits no previously assigned rating. Log every rejection and source evidence. Do not silently repair original analysis inputs or pair full-source ratings with an unverified original text input.

## Blinding and presentation
Use temporary Q identifiers for source-quality review without displaying KL, score band or sampling cell. Once quality screening is complete, shuffle selected records with seed 2026120199 and assign S001-S054. Preserve full supplied words, permitting only whitespace reflow and paragraph locators; do not silently invent missing text or correct substantive content.

Use six randomly ordered batches of nine speeches. Each model receives only rubric, speech text and blank rating sheet, with no scores, bands, sampling metadata, prior ratings, paper conclusions or reviewer comments. Author/date clues inside original texts remain: this is index blinding, not identity blinding.
Each batch should be coded in a fresh conversation with the identical prompt, without a desired score distribution. Retain first completed assessments and raw outputs. Record the interface-displayed model identifier, date and any settings actually available; do not invent inaccessible version/parameter information.

Select an optional six-speech author audit randomly, one speech per bank-period group, using separate seed 2026120106. Hide scores and both AI ratings from the author until their judgments are recorded. This is an author audit, not outside independent human validation. The author need not complete this before AI coding starts.

## Analysis fixed before ratings
Analyze each model separately on A and B; do not choose whichever model, dimension or alternative rating looks best. Report sample sizes, exclusions, exact agreement, ordinal linear-weighted Cohen kappa, raw contingency tables and disagreements.
Primary descriptive associations: Spearman correlation of KL with A and B for each model.
Secondary diagnostics: correlation between global ranks after subtracting bank-period group means; within-group Spearman correlations where defined; leave-one-bank-out associations; and results excluding unresolved source-quality cases. Report score distributions and concrete successes/failures, including subject/genre differences.
The equal allocation across bank-period-score cells intentionally changes the corpus composition. Unweighted results describe this validation design, not corpus prevalence or corpus-wide predictive performance. No arbitrary pass/fail p-value threshold, no post-hoc threshold optimization, and no changing the existing index or benchmark to improve agreement.

Source checks, protocol, sampling code, scores, first rating outputs and analysis code will be retained for replication. Protocol and final packet hashes will be recorded before ratings. No public preregistration is claimed.
