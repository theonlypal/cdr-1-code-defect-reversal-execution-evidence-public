"""Blinded adjudication of unresolved prose. Alias, code, contract and raw review only."""
import argparse
from common import BASE,DATA,HERE,now,read,sortkey,write_json
from evidence import all_rows
from grade import adjudicate
INBOX=BASE/"adjudication"
def prepare():
    rows,pending=all_rows();byid={r["trial"]:r for r in rows};fixtures=read(HERE/"fixtures.json")
    INBOX.mkdir(exist_ok=False)
    papers=[];links={}
    for slot,text in pending:
        alias=sortkey("blind/"+slot["trial"])[:16]
        fixture=fixtures[slot["fixture"]]
        papers.append(dict(alias=alias,contract=fixture["contract"],code=fixture["code"],review=text))
        links[alias]=dict(trial=slot["trial"],fixture=slot["fixture"],response_sha256=byid[slot["trial"]]["response_sha256"])
    write_json(INBOX/"cases.json",sorted(papers,key=lambda x:x["alias"]))
    write_json(INBOX/"links.json",links)
    print("Blind cases",len(papers))
def apply(path):
    links=read(INBOX/"links.json"); labels=read(path);tables=read(HERE/"witness-tables.json")
    if set(labels)!=set(links):raise ValueError("Every blind case requires one judgement")
    out={}
    for alias,label in labels.items():
        link=links[alias]
        adjudicate(label,tables[link["fixture"]])
        out[link["trial"]]=dict(label,blind_id=alias,response_sha256=link["response_sha256"])
    write_json(DATA/"adjudications.json",out)
    write_json(DATA/"adjudication-provenance.json",dict(at=now(),method="frozen blinded semantic rubric with executable witness required for TP",count=len(out)))
    print("Bound judgements",len(out))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["prepare","apply"]);p.add_argument("path",nargs="?")
    a=p.parse_args()
    if a.action=="prepare":prepare()
    else:
        from pathlib import Path
        apply(Path(a.path))
