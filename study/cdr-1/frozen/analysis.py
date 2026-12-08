"""Paired finite-sample summaries. All rates and counts use unrounded numerators."""
import itertools
import math
from collections import Counter,defaultdict

STATES=("clean","defective","repaired")
ARMS=("A","B")
TOTAL=360
INVALID={"OPERATIONAL","IDENTITY","PROTOCOL"}

def rate(n,d):
    return n/d if d else None

def wilson(n,d):
    if not d: return None
    z=1.959963984540054
    p=n/d; denom=1+z*z/d
    mid=(p+z*z/(2*d))/denom
    half=z*math.sqrt(p*(1-p)/d+z*z/(4*d*d))/denom
    return [0.0 if n==0 else max(0,mid-half),1.0 if n==d else min(1,mid+half)]

def pair_test(plus,minus):
    d=plus+minus
    if not d: return 1.0
    return min(1.0,2*sum(math.comb(d,i) for i in range(min(plus,minus)+1))/(2**d))

def cluster_test(shifts):
    active=[x for x in shifts if x]
    threshold=abs(sum(active))
    if not active or threshold==0: return 1.0
    count=sum(abs(sum(x*s for s,x in zip(signs,active)))>=threshold for signs in itertools.product((-1,1),repeat=len(active)))
    return count/(2**len(active))

def metric(r):
    return r["finding"]=="TP" if r["state"]=="defective" else r["kind"]=="V0"

def summarize(rows,phase="WAITING",reason=None,dispatched=0):
    result={"phase":phase,"reason":reason,"scheduled":TOTAL,"dispatched":dispatched,"received":len(rows),"arms":{},"pairs":{},"gates":{},
            "known_cost_nusd":sum(r["cost_nusd"] or 0 for r in rows),"unknown_cost":sum(r["cost_nusd"] is None for r in rows),
            "pending":sum(r["finding"]=="PENDING" for r in rows),"invalid":sum(r["kind"] in INVALID for r in rows)}
    grouped=defaultdict(dict)
    for r in rows: grouped[r["fixture"]][r["arm"]]=r
    for arm in ARMS:
        rr=[r for r in rows if r["arm"]==arm]
        tp=sum(r["finding"]=="TP" for r in rr); fp=sum(r["finding"]=="FP" for r in rr)
        positive=sum(r["state"]=="defective" for r in rr)
        pending_def=sum(r["state"]=="defective" and r["finding"]=="PENDING" for r in rr)
        fn=positive-tp-pending_def
        cost=sum(r["cost_nusd"] or 0 for r in rr)
        states={}
        for state in STATES:
            sub=[r for r in rr if r["state"]==state]
            n=sum(metric(r) for r in sub)
            resolved=len(sub)-sum(r["finding"]=="PENDING" and state=="defective" for r in sub)
            states[state]={"yes":n,"recorded":len(sub),"resolved":resolved,"rate":rate(n,resolved),"ci95":wilson(n,resolved)}
        triplets=defaultdict(dict)
        for r in rr:
            if r["kind"] not in INVALID and (r["state"]!="defective" or r["finding"]!="PENDING"):
                triplets[(r["family"],r["variant"])][r["state"]]=metric(r)
        complete=[v for v in triplets.values() if len(v)==3]
        result["arms"][arm]={"recorded":len(rr),"states":states,"full_reversals":sum(all(v.values()) for v in complete),"complete_triplets":len(complete),"tp":tp,"fp":fp,"fn":fn,"precision":rate(tp,tp+fp),"recall":rate(tp,tp+fn),
                           "f1":rate(2*tp,2*tp+fp+fn),"correct_v0":sum(r["kind"]=="V0" and r["state"]!="defective" for r in rr),
                           "incorrect_v0":sum(r["kind"]=="V0" and r["state"]=="defective" for r in rr),"cost_nusd":cost,
                           "input_tokens":sum(r["input_tokens"] or 0 for r in rr),"output_tokens":sum(r["output_tokens"] or 0 for r in rr),
                           "classes":dict(Counter(r["kind"] for r in rr)),"pending":sum(r["finding"]=="PENDING" for r in rr)}
    for state in STATES:
        matched=[v for v in grouped.values() if len(v)==2 and v["A"]["state"]==state and all(r["kind"] not in INVALID and (state!="defective" or r["finding"]!="PENDING") for r in v.values())]
        differences=[int(metric(v["B"]))-int(metric(v["A"])) for v in matched]
        shifts=defaultdict(int)
        for v,x in zip(matched,differences): shifts[v["A"]["family"]]+=x
        plus=differences.count(1); minus=differences.count(-1)
        result["pairs"][state]={"pairs":len(matched),"B_only":plus,"A_only":minus,"delta":rate(sum(differences),len(differences)),
                                "mcnemar_p":pair_test(plus,minus) if matched else None,"family_flip_p":cluster_test(shifts.values()) if matched else None}
    ready=phase!="STOPPED" and len(rows)==TOTAL and result["pending"]==0 and result["invalid"]==0 and all(p["pairs"]==60 for p in result["pairs"].values())
    if ready:
        a,b=[result["arms"][arm]["states"] for arm in ARMS]
        checks={"clean_95":b["clean"]["yes"]>=57,"defect_95":b["defective"]["yes"]>=57,"repaired_95":b["repaired"]["yes"]>=57,
                "higher_clean_and_repaired":all(b[s]["yes"]>a[s]["yes"] for s in ("clean","repaired")),
                "recall_margin":b["defective"]["yes"]+3>=a["defective"]["yes"]}
        result.update(gates=checks,verdict="PASS" if all(checks.values()) else "FAIL")
    else:
        result["verdict"]="INCOMPLETE" if phase in {"COMPLETE","STOPPED","VERIFIED"} else "PENDING"
    return result
