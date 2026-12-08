"""Dispatch one frozen request per scheduled slot. Only POST this experiment to OpenAI."""
import argparse
import concurrent.futures as futures
import http.client
import itertools
import json
import os
import ssl
import time
from pathlib import Path
from analysis import summarize,INVALID
from common import CAP,DATA,HERE,MAX_INPUT,MAX_OUTPUT,MODEL,RESERVE,atomic,charge,frozen,new,now,read,sha,wire,write_json
from evidence import evidence_row
from grade import observe
from validate import validate

SAFE_HEADERS={"date","content-type","content-length","x-request-id","openai-processing-ms","x-ratelimit-remaining-requests","x-ratelimit-remaining-tokens","retry-after"}

class Journal:
    def __init__(self,path):
        self.fp=path.open("xb");self.tip="0"*64;self.i=0
    def add(self,event,**facts):
        self.i+=1
        item=dict(i=self.i,at=now(),prev=self.tip,event=event,**facts)
        self.tip=sha(wire(item));self.fp.write(wire(dict(item,hash=self.tip))+b"\n")
        self.fp.flush();os.fsync(self.fp.fileno())

def fetch(key,body):
    status=None;raw=b"";headers={};problem=""
    conn=http.client.HTTPSConnection("api.openai.com",timeout=90,context=ssl.create_default_context())
    try:
        conn.request("POST","/v1/chat/completions",body=body,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","Accept":"application/json","Accept-Encoding":"identity"})
        response=conn.getresponse();status=response.status
        headers={k.lower():v for k,v in response.getheaders() if k.lower() in SAFE_HEADERS}
        try:raw=response.read()
        except http.client.IncompleteRead as e:raw=e.partial;problem="IncompleteRead"
    except (OSError,http.client.HTTPException) as exc:
        problem=type(exc).__name__
    finally:conn.close()
    return status,headers,raw,problem,now()

def run(key):
    digest=frozen();validation,tables=validate()
    assert validation==read(HERE/"validation.json") and tables==read(HERE/"witness-tables.json")
    schedule=read(HERE/"schedule.json");truth=read(HERE/"private-key.json")
    assert len(schedule)*RESERVE<=CAP
    DATA.mkdir(mode=0o700,exist_ok=False)
    trials=DATA/"trials";trials.mkdir()
    journal=Journal(DATA/"events.jsonl");seen=[];accounted=0;sent=0;halt=None;bad=0
    journal.add("start",freeze_sha256=digest,cap_nusd=CAP,model=MODEL,endpoint="https://api.openai.com/v1/chat/completions",scheduled=len(schedule))
    def update(phase):
        atomic(DATA/"live.json",summarize(seen,phase,halt,sent))
    update("RUNNING")
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        for _,group in itertools.groupby(schedule,key=lambda r:(r["position"]-1)//6):
            if halt:break
            waiting=list(group);active={}
            while active or (waiting and not halt):
                while waiting and len(active)<3 and not halt:
                    if accounted+(len(active)+1)*RESERVE>CAP:
                        halt="SPEND_CEILING";break
                    slot=waiting.pop(0);path=trials/slot["trial"];path.mkdir()
                    body=(HERE/"requests"/(slot["trial"]+".json")).read_bytes()
                    if sha(body)!=slot["request_sha256"] or len(body)+256>MAX_INPUT:raise ValueError("Request integrity")
                    new(path/"request.bin",body);started=now()
                    journal.add("dispatch",trial=slot["trial"],position=slot["position"],request_sha256=sha(body),started=started)
                    sent+=1;active[pool.submit(fetch,key,body)]=(slot,path,started);time.sleep(.12)
                if not active:break
                done,_=futures.wait(active,return_when=futures.FIRST_COMPLETED)
                for f in sorted(done,key=lambda x:active[x][0]["position"]):
                    slot,path,started=active.pop(f);status,headers,raw,transport,ended=f.result()
                    new(path/"response.bin",raw)
                    ob,_=observe(status,transport,raw);cost=charge(ob["usage"])
                    settled=cost if cost is not None else RESERVE
                    meta=dict(trial=slot["trial"],requested_model=MODEL,started=started,finished=ended,status=status,headers=headers,transport=transport,
                              request_sha256=slot["request_sha256"],response_sha256=sha(raw),usage=ob["usage"],finish_reason=ob["finish"],cost_nusd=cost,reserved_or_accounted_nusd=settled)
                    write_json(path/"receipt.json",meta);accounted+=settled
                    journal.add("receipt",trial=slot["trial"],receipt_sha256=sha((path/"receipt.json").read_bytes()),accounted_nusd=settled)
                    r=evidence_row(slot,meta,raw,truth[slot["fixture"]],tables[slot["fixture"]])
                    seen.append(r);bad=bad+1 if r["kind"] in INVALID else 0
                    if not halt:
                        if status in {400,401,402,403,404,429}:halt="HTTP_"+str(status)
                        elif r["kind"]=="IDENTITY":halt="RETURNED_MODEL"
                        elif status==200 and (cost is None or r["input_tokens"]>MAX_INPUT or r["output_tokens"]>MAX_OUTPUT):halt="USAGE_OUTSIDE_RESERVATION"
                        elif bad>=4:halt="FOUR_PROVIDER_ERRORS"
                update("RUNNING")
    phase="COMPLETE" if len(seen)==len(schedule) and not halt else "STOPPED"
    summary=dict(phase=phase,reason=halt,recorded=len(seen),dispatched=sent,untouched=len(schedule)-sent,accounted_or_reserved_nusd=accounted,freeze_sha256=digest)
    journal.add("end",**summary);journal.fp.close()
    write_json(DATA/"run.json",dict(summary,event_tip=journal.tip))
    update("ADJUDICATION" if phase=="COMPLETE" and any(r["finding"]=="PENDING" for r in seen) else phase)
    print(json.dumps(summary),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true",required=True)
    parser.add_argument("--ceiling-usd",required=True,choices=["3.88"])
    parser.parse_args()
    if DATA.exists():raise SystemExit("Existing evidence directory; refusing second start")
    keyfile=Path.home()/"void-matrix-api-keys"/"OpenAI API Key.txt"
    lines=keyfile.read_text().splitlines()
    if len(lines)!=1 or not lines[0].startswith("sk-") or lines[0]!=lines[0].strip():raise SystemExit("Credential format")
    run(lines[0])
