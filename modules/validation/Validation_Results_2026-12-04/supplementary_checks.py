"""Post-rating source and evidence diagnostics. Original outputs are preserved.
Usage: python -X utf8 supplementary_checks.py LARGER_ROOT OUTPUT_DIR
New exclusions below were defined after ratings on source/documentation grounds.
"""
from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np
root,out=map(Path,sys.argv[1:3])
d=pd.read_csv(out/'ratings_joined_with_index.csv')
def rho(x,y):
    a=pd.Series(x).rank(method='average').to_numpy()
    b=pd.Series(y).rank(method='average').to_numpy()
    return None if min(len(a),len(b))<3 or np.ptp(a)==0 or np.ptp(b)==0 else float(np.corrcoef(a,b)[0,1])
def stats(p):
    return {c:dict(n=len(p),rho=rho(p.KL_base_to_row,p[c])) for c in ['Claude_A','ChatGPT_A','Claude_B','ChatGPT_B']}
r={'date':'2026-12-04','status':'Post-rating diagnostic; not a new primary analysis',
 'exclude_S032':stats(d[d.blind_id!='S032']),
 'exclude_S032_and_two_fixed_flags':stats(d[(d.blind_id!='S032')&(d.status!='accept_flagged')]),
 'exclude_six_missing_Claude_B_evidence_fields':stats(d[~d.blind_id.isin(['S030','S031','S032','S033','S034','S035'])]),
 'source_decisions':[
 {'blind_id':'S032','decision':'Confirmed missing substantive continuation in supplied text',
 'source_url':'https://www.ecb.europa.eu/press/key/date/2017/html/sp170406_1.en.html',
 'checked':'2026-12-04','evidence':'Supplied text ends with Chart 4 notes. Official speech continues with Chart 5, further FCI discussion, a Monetary policy rules section, and subsequent policy discussion. This is substantive, not just absent figures.',
 'action':'Keep original ratings/sample/output immutable. Report n=53 and n=51 sensitivity; do not attach old ratings to full replacement text or rerate after seeing index.'},
 {'blind_id':'S018','decision':'Prior official-source ending check retained',
 'source_url':'https://www.bankofengland.co.uk/-/media/boe/files/speech/2007/mervyn-king-cbi-dinner.pdf',
 'evidence':'Prior blinded source review recorded substantive ending match. Current reader flag concerns open quotation/closing punctuation; no additional substantive gap established in this review.',
 'action':'No new exclusion beyond conservative all-flags diagnostic.'}],
 'evidence_field_gaps':{'Claude':['S030','S031','S032','S033','S034','S035'],
 'dimension':'B','explanation':'These rows have score rationales and counterevidence, but no dedicated B entry in evidence_paragraphs. Existing quotations match supplied paragraphs. Raw records are preserved; no evidence is invented or reclassified.'},
 'input_sha256':hashlib.sha256((out/'ratings_joined_with_index.csv').read_bytes()).hexdigest()}
(out/'supplementary_checks.json').write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps({k:r[k] for k in ['exclude_S032','exclude_S032_and_two_fixed_flags','exclude_six_missing_Claude_B_evidence_fields']},indent=2))
