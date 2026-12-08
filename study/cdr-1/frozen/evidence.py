import csv
import io
import json
from common import DATA,HERE,charge,read,sha
from grade import adjudicate,finding,observe

def evidence_row(slot, meta, raw, truth, table, decision=None):
    ob, text=observe(meta["status"],meta["transport"],raw)
    result=finding(ob["kind"],text,table)
    if decision:
        if result!="PENDING" or decision.get("response_sha256")!=sha(raw):
            raise ValueError("Adjudication not bound to an undecided raw response")
        result=adjudicate(decision,table)
    usage=ob["usage"] if isinstance(ob["usage"],dict) else {}
    details=usage.get("prompt_tokens_details") or {}
    return dict(**slot,**truth,kind=ob["kind"],finding=result,http_status=meta["status"],finish=ob["finish"],
                content_present=ob.get("content_present"),content_type=ob.get("content_type"),visible_bytes=ob["bytes"],
                requested_model=meta["requested_model"],model=ob["model"],response_id=ob["response_id"],input_tokens=usage.get("prompt_tokens"),
                cached_input_tokens=details.get("cached_tokens") if isinstance(details,dict) else None,output_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),cost_nusd=charge(usage),response_sha256=sha(raw),
                started=meta["started"],finished=meta["finished"],transport=meta["transport"])

def decisions():
    p=DATA/"adjudications.json"
    return read(p) if p.is_file() else {}

def all_rows():
    sched=read(HERE/"schedule.json");truth=read(HERE/"private-key.json");tables=read(HERE/"witness-tables.json");judged=decisions()
    result=[];pending=[]
    for slot in sched:
        key=slot["fixture"];p=DATA/"trials"/slot["trial"]
        if not (p/"receipt.json").is_file():continue
        meta=read(p/"receipt.json");raw=(p/"response.bin").read_bytes()
        row=evidence_row(slot,meta,raw,truth[key],tables[key],judged.get(slot["trial"]))
        result.append(row)
        if row["finding"]=="PENDING":
            _,text=observe(meta["status"],meta["transport"],raw)
            pending.append((slot,text))
    if set(judged)-{r["trial"] for r in result}:raise ValueError("Unknown adjudication")
    return result,pending

def csv_bytes(rows):
    buf=io.StringIO(newline="")
    if rows:
        fields=list(rows[0])
        writer=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n")
        writer.writeheader();writer.writerows(rows)
    return buf.getvalue().encode("utf-8")
