"""Compare freshly computed results to archived manuscript references."""
from pathlib import Path
import json,sys,math
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parent.parent
O=Path(sys.argv[1])
rows=[]
for ref in sorted((R/"reference").rglob("*.csv")):
    group=ref.parent.name
    target=(O/"modules"/group/ref.name)
    if group=="validation":target=O/"modules/validation/reproduced"/ref.name
    if group=="topic_sensitivity":target=O/"modules/topic_sensitivity/results"/ref.name
    a=pd.read_csv(ref);b=pd.read_csv(target)
    pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=1e-9,atol=1e-9)
    rows.append({"file":str(ref.relative_to(R)),"rows":len(a),"status":"PASS"})
def compare(a,b,path=""):
    if isinstance(a,dict):
        for k,v in a.items():
            if k in ["created_utc","input_sha256","elapsed_seconds"]:continue
            compare(v,b[k],path+"/"+k)
    elif isinstance(a,list):
        assert len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+"/"+str(i))
    elif isinstance(a,(float,int)) and not isinstance(a,bool):
        assert math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-9),path
    else:assert a==b,(path,a,b)
for n in ["validation_results.json","supplementary_checks.json"]:
    compare(json.loads((R/"reference/validation"/n).read_text(encoding="utf-8")),
            json.loads((O/"modules/validation/reproduced"/n).read_text(encoding="utf-8")))
assert (R/"reference/manuscript/Table1_Corrected.md").read_text(encoding="utf-8")==(O/"modules/manuscript/Table1_Corrected.md").read_text(encoding="utf-8")
report={"status":"PASS","numeric_tolerance":{"relative":1e-9,"absolute":1e-9},"csv_checks":rows,"table1_formatted_text_equal":True,"validation_json_equal_ignoring_creation_and_file_digest":True}
(O/"verification_report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))
