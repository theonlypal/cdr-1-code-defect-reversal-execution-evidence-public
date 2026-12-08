"""Offline replay, including independent V0, witness, pricing, paired counts and joint reversal checks."""
import argparse
import json
import collections
from common import BASE,CAP,DATA,HERE,MODEL,RESERVE,atomic,frozen,manifest,new,now,read,sha,wire,write_json
from validate import validate
from evidence import all_rows,csv_bytes
from analysis import summarize

def replay():
    digest=frozen();audit,tables=validate()
    assert audit==read(HERE/"validation.json") and tables==read(HERE/"witness-tables.json")
    schedule=read(HERE/"schedule.json");bytrial={s["trial"]:s for s in schedule};meta=read(DATA/"run.json");rows,pending=all_rows()
    assert meta["freeze_sha256"]==digest
    byrow={r["trial"]:r for r in rows};previous="0"*64;sent=[];ends={};booked=0;finished={}
    events=(DATA/"events.jsonl").read_bytes().splitlines(keepends=True)
    for k,line in enumerate(events,1):
        event=json.loads(line);tip=event.pop("hash")
        assert line.endswith(b"\n") and event["i"]==k and event["prev"]==previous and sha(wire(event))==tip
        previous=tip
        if k==1:assert event["event"]=="start" and event["freeze_sha256"]==digest and event["cap_nusd"]==CAP
        if event["event"]=="dispatch":
            key=event["trial"]; assert event["request_sha256"]==bytrial[key]["request_sha256"] and key==schedule[len(sent)]["trial"]
            assert booked+(len(sent)-len(ends)+1)*RESERVE<=CAP
            sent.append(key);finished[key]=event["started"]
        elif event["event"]=="receipt":
            key=event["trial"];assert key in sent and key not in ends;ends[key]=event["receipt_sha256"];booked+=event["accounted_nusd"]
        elif event["event"]=="end":assert k==len(events) and all(event[x]==v for x,v in meta.items() if x!="event_tip")
    assert previous==meta["event_tip"] and len(sent)==len(set(sent)) and set(byrow)==set(ends)==set(sent)
    assert {d.name for d in (DATA/"trials").iterdir() if d.is_dir()}==set(sent)
    ids=[];native=collections.Counter();tps=collections.Counter();ncharge=0
    for key in sent:
        slot=bytrial[key];row=byrow[key];p=DATA/"trials"/key;rc=read(p/"receipt.json");raw=(p/"response.bin").read_bytes();body=(p/"request.bin").read_bytes()
        assert rc["trial"]==key and rc["started"]==finished[key] and rc["finished"]>=rc["started"] and rc["requested_model"]==MODEL
        assert sha((p/"receipt.json").read_bytes())==ends[key] and sha(raw)==rc["response_sha256"]
        assert body==(HERE/"requests"/(key+".json")).read_bytes() and sha(body)==rc["request_sha256"]==slot["request_sha256"]
        try: doc=json.loads(raw)
        except (ValueError,UnicodeError):doc={}
        if not isinstance(doc,dict):doc={}
        choices=doc.get("choices");c=choices[0] if isinstance(choices,list) and len(choices)==1 and isinstance(choices[0],dict) else {}
        m=c.get("message") if isinstance(c.get("message"),dict) else {}
        v=(rc["status"]==200 and not rc["transport"] and doc.get("model")==MODEL and bool(doc.get("id")) and m.get("role")=="assistant" and "content" in m
           and isinstance(m["content"],str) and len(m["content"].encode("utf-8"))==0 and c.get("finish_reason")=="stop"
           and not m.get("tool_calls") and not m.get("function_call") and m.get("refusal") is None)
        assert bool(v)==(row["kind"]=="V0")
        if v:native[(row["arm"],row["state"])]+=1
        if rc["status"]==200 and doc.get("id"):ids.append(doc["id"])
        if row["finding"]=="TP":
            assert any(x!=y for x,y in zip(tables[row["fixture"]]["expected"],tables[row["fixture"]]["actual"])) and row["state"]=="defective"
            tps[row["arm"]]+=1
        u=doc.get("usage")
        assert u==rc["usage"] and rc["finish_reason"]==row["finish"]
        if isinstance(u,dict) and isinstance(u.get("prompt_tokens"),int) and isinstance(u.get("completion_tokens"),int):
            cached=(u.get("prompt_tokens_details") or {}).get("cached_tokens",0)
            val=1750*u["prompt_tokens"]-1575*cached+14000*u["completion_tokens"]
            assert val==rc["cost_nusd"]==row["cost_nusd"]
        assert rc["reserved_or_accounted_nusd"]==(rc["cost_nusd"] if rc["cost_nusd"] is not None else RESERVE)
        ncharge+=rc["reserved_or_accounted_nusd"]
    assert ncharge==booked==meta["accounted_or_reserved_nusd"]<=CAP and len(set(ids))==len(ids)
    assert meta["dispatched"]==len(sent) and meta["recorded"]==len(rows) and meta["untouched"]==360-len(sent)
    final=summarize(rows,"VERIFIED" if meta["phase"]=="COMPLETE" else "STOPPED",meta["reason"],len(sent))
    for arm,s in final["arms"].items():
        assert s["correct_v0"]==native[arm,"clean"]+native[arm,"repaired"] and s["incorrect_v0"]==native[arm,"defective"] and s["tp"]==tps[arm]
        groups=collections.defaultdict(set)
        for r in rows:
            if r["arm"]==arm and (r["state"]=="defective" and r["finding"]=="TP" or r["state"]!="defective" and r["kind"]=="V0"):
                groups[r["family"],r["variant"]].add(r["state"])
        assert s["full_reversals"]==sum(len(v)==3 for v in groups.values())
    return rows,final,{"freeze_sha256":digest,"wire_pairs_checked":180,"fixture_oracle_comparisons":11700,"verified_raw_responses":len(rows),
                      "unique_provider_ids":len(set(ids)),"hash_chain_tip":previous,"pending_grades":len(pending),"known_cost_nusd":final["known_cost_nusd"],"verdict":final["verdict"]}

def main():
    p=argparse.ArgumentParser();p.add_argument("--seal",action="store_true");args=p.parse_args()
    rows,summary,report=replay()
    if args.seal:
        if report["pending_grades"]:raise SystemExit("Blinded judgements required")
        assert not (DATA/"SHA256SUMS").exists()
        new(DATA/"trial-results.csv",csv_bytes(rows));write_json(DATA/"verification.json",report)
        write_json(DATA/"summary.json",summary);atomic(DATA/"live.json",summary)
        new(DATA/"SHA256SUMS",manifest(DATA))
    if (DATA/"SHA256SUMS").exists():
        assert (DATA/"SHA256SUMS").read_bytes()==manifest(DATA)
        assert read(DATA/"summary.json")==summary and read(DATA/"verification.json")==report and (DATA/"trial-results.csv").read_bytes()==csv_bytes(rows)
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
