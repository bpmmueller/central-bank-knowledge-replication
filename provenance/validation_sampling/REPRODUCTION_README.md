# Reproducing the larger sample

Keep this directory out of rating conversations: it contains index values and selection metadata.

Required input files are in the existing validation_sources directory:
- Full consolidated with KL second loop with controls Stata 20251229.csv
- Full consolidated speeches 20251221.csv
- Full consolidated speeches 20251221(1).xlsx
- Australia NZ Canada BOE FED ECB curated(1).xlsx

The pilot directory must contain score_key_DO_NOT_OPEN_YET.json, used programmatically to exclude the original 12 texts.

Run with Python 3.12, numpy and openpyxl. The prepared run used Python 3.12.14; installed dependency versions are recorded in runtime_versions.json.

To reproduce in a NEW empty output directory:
1. Copy protocol_v2.md to the new coordinator directory.
2. Run select_larger_sample.py SOURCE_DIR PILOT_DIR NEW_COORDINATOR_DIR.
3. Copy the recorded quality_decisions.json to that directory. Those decisions are manually recorded source checks; the script does not independently repeat the web review.
4. Run apply_quality_decisions.py NEW_COORDINATOR_DIR SOURCE_DIR.
5. Copy Rubric_v2.txt and Claude_Prompt.txt to the new larger-sample root, and copy build_reader_packets.py to its coordinator directory.
6. Run build_reader_packets.py SOURCE_DIR NEW_LARGER_ROOT.

The initial state and reserve order remain immutable. apply_quality_decisions.py replays decisions sequentially and writes a separate screened state. All replacements stay in the original cell; tercile boundaries are not recomputed after exclusions. Final presentation uses seed 2026120199, and the optional author draw uses 2026120106.

build_reader_packets.py refuses to overwrite a frozen final packet. Its assertions verify 54 unique texts, three observations in every cell, matching source-text hashes, preservation of all non-whitespace tokens, six audit IDs, and separation of reader ZIPs from coordinator keys. Packet hashes are in final_packet_lock.json. Reproduction timestamps and ZIP container metadata can differ; compare the underlying text and selection hashes.

The scale definitions and analysis plan are in protocol_v2.md. Do not use known outcomes to alter selection, labels, thresholds or the index. Keep first assessments and any subsequent formatting corrections separately. No new ratings are present yet. check_returned_ratings.py validates returned CSVs using blinded text only; it does not open the index key.
