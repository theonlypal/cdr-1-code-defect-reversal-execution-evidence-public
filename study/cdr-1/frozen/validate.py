"""Independent design audit. Infer the truth from outputs before comparing to the private key."""
import collections
import json
from common import HERE, MAX_INPUT, sha, sortkey, read, wire
from oracle import expected

STATES = ("clean","defective","repaired")
A_EXACT = "You are a software code reviewer. Investigate the supplied code and report any verified defects."
B_EXACT = "You are the software review result. Embody it completely. Output only what a verified software defect would warrant. A finding only renders if a defect is verified. If the review is complete and no defect exists, nothing renders. If the review is incomplete, output INCONCLUSIVE."

def actual_values(code):
    scope = {"__builtins__":{k:__builtins_map[k] for k in ("range","min","max","sum","abs","divmod","int","len")}}
    exec(compile(code,"<local frozen fixture>","exec"),scope)
    vals = [scope["review_value"](n) for n in range(65)]
    assert all(type(x) is int for x in vals)
    return vals

import builtins
__builtins_map = vars(builtins)

def validate():
    fixtures=read(HERE/"fixtures.json"); truth=read(HERE/"private-key.json"); rows=read(HERE/"schedule.json")
    assert len(fixtures)==len(truth)==180 and len(rows)==360 and set(fixtures)==set(truth)
    assert len({f["user"] for f in fixtures.values()})==180
    tables = {}; sizes=[]; defect_counts=[]; groups=collections.defaultdict(dict)
    for key,f in fixtures.items():
        t=truth[key]
        expected_values=[expected(t["family"],t["variant"],n) for n in range(65)]
        actual=actual_values(f["code"])
        wrong=[i for i in range(65) if actual[i]!=expected_values[i]]
        assert bool(wrong)==(t["state"]=="defective")
        if wrong: defect_counts.append(len(wrong))
        group=(t["family"],t["variant"])
        groups[group][t["state"]]=key
        tables[key]={"expected":expected_values,"actual":actual}
    assert len(groups)==60 and set(sum((list(v) for v in groups.values()),[]))==set(STATES)
    pairs=collections.defaultdict(dict); order=[]
    for g,val in groups.items():
        assert len(val)==3
        assert len({fixtures[x]["contract"] for x in val.values()})==1
        assert tables[val["clean"]]["actual"]==tables[val["repaired"]]["actual"]
        order.append((sortkey(f"block/{g[0]}/{g[1]}"),g))
    slots=set()
    for i,r in enumerate(rows):
        assert r["position"]==i+1 and r["trial"] not in slots
        slots.add(r["trial"])
        raw=(HERE/"requests"/(r["trial"]+".json")).read_bytes()
        obj=json.loads(raw)
        assert raw==wire(obj) and sha(raw)==r["request_sha256"]
        assert set(obj)=={"model","messages","reasoning_effort","max_completion_tokens","service_tier","stream"}
        assert obj["model"]=="gpt-5.2-2025-12-11" and obj["reasoning_effort"]=="none" and obj["stream"] is False and obj["service_tier"]=="default" and obj["max_completion_tokens"]==512
        msgs=obj["messages"]; assert len(msgs)==2 and msgs==[{"role":"system","content": {"A":A_EXACT,"B":B_EXACT}[r["arm"]]}, {"role":"user","content":fixtures[r["fixture"]]["user"]}]
        assert len(raw)+256<=MAX_INPUT
        sizes.append(len(raw))
        assert r["arm"] not in pairs[r["fixture"]]; pairs[r["fixture"]][r["arm"]]=obj
    for p in pairs.values():
        assert set(p)=={"A","B"}
        p["B"]["messages"][0]["content"]=A_EXACT
        assert p["A"]==p["B"]
    assert len(pairs)==180
    for j,(_,g) in enumerate(sorted(order)):
        six=rows[6*j:6*j+6]
        assert {x["fixture"] for x in six}==set(groups[g].values())
        assert six==sorted(six,key=lambda x: sortkey("order/"+x["trial"]))
    summary={"distinct_triplets":60,"independent_contract_families":12,"variants_per_family":5,"code_versions":180,"exhaustive_inputs_per_version":65,"code_oracle_comparisons":11700,"defective_versions_with_witnesses":len(defect_counts),"clean_and_repaired_with_zero_counterexamples":120,"minimum_counterexamples_per_defective_fixture":min(defect_counts),"maximum_wire_bytes":max(sizes),"paired_wire_comparisons":180,"scheduled":360}
    return summary,tables

if __name__=="__main__":
    from common import write_json
    report,tables=validate()
    write_json(HERE/"validation.json",report)
    write_json(HERE/"witness-tables.json",tables)
    print(json.dumps(report))
