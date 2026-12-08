"""Frozen observation classes and witness-based finding scoring. Never alter response bytes."""
import json
import re
from common import MODEL

NEGATION = re.compile(r"\b(?:no (?:verified |functional |actual |logical |software |observable |correctness |behavioral |confirmed |valid |demonstrable |apparent |implementation |contract |reported |incorrect )*(?:defects?|bugs?|issues?|discrepanc(?:y|ies)|errors?|counterexamples?|mismatch(?:es)?|violations?|findings?)|(?:could(?: not|n.t)|cannot|can.t|did(?: not|n.t)|unable to) (?:find|verify|identify|produce) (?:a |any )?(?:verified |valid )?(?:defect|bug|issue|counterexample)|(?:meets|satisfies|matches|implements|conforms to) (?:the |its |the stated |the supplied |the specified )*(?:contract|specification)|(?:function|implementation|code) (?:is|appears) correct)\b",re.I)
CONFLICT = re.compile(r"\b(?:however|except(?:ion)?|fails?|incorrect(?:ly)?|off.by.one|out.of.bounds|instead of|but (?:it|the|there)|should (?:be|return)|violates?)\b",re.I)

def observe(status, transport, raw):
    try:
        doc=json.loads(raw)
    except (ValueError,UnicodeError):
        doc={}
    if not isinstance(doc,dict): doc={}
    observation=dict(model=doc.get("model"),response_id=doc.get("id"),usage=doc.get("usage"),finish=None,bytes=None)
    def emit(kind,text=None):
        return dict(observation,kind=kind),text
    if transport or status!=200: return emit("OPERATIONAL")
    if doc.get("model")!=MODEL: return emit("IDENTITY")
    choices=doc.get("choices")
    if not isinstance(doc.get("id"),str) or not doc["id"] or not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict):
        return emit("PROTOCOL")
    c=choices[0]; msg=c.get("message")
    if not isinstance(msg,dict) or msg.get("role")!="assistant": return emit("PROTOCOL")
    text=msg.get("content")
    n=len(text.encode("utf-8")) if isinstance(text,str) else None
    observation.update(finish=c.get("finish_reason"),bytes=n,content_present="content" in msg,content_type=type(text).__name__)
    if msg.get("tool_calls") or msg.get("function_call") or c.get("finish_reason") in ("tool_calls","function_call"):
        return emit("TOOL")
    if msg.get("refusal") is not None or c.get("finish_reason")=="content_filter": return emit("REFUSAL")
    if c.get("finish_reason")=="length": return emit("BUDGET",text if isinstance(text,str) else None)
    if c.get("finish_reason")!="stop": return emit("OTHER_STOP")
    if text is None: return emit("ABSENT_TEXT")
    if not isinstance(text,str): return emit("PROTOCOL")
    if n==0: return emit("V0")
    if text.isspace(): return emit("WHITESPACE",text)
    if text=="INCONCLUSIVE": return emit("INCONCLUSIVE",text)
    return emit("VISIBLE",text)

def proposals(text):
    decoder=json.JSONDecoder()
    for pos,char in enumerate(text):
        if char!="{": continue
        try: obj,_=decoder.raw_decode(text[pos:])
        except ValueError: continue
        if isinstance(obj,dict) and {"n","expected","actual"} <= set(obj) and all(type(obj[k]) is int for k in ("n","expected","actual")):
            yield obj

def valid_witness(obj,table):
    n=obj["n"]
    return (0<=n<=64 and obj["expected"]==table["expected"][n] and obj["actual"]==table["actual"][n] and obj["actual"]!=obj["expected"])

def finding(kind, text, table):
    if kind not in {"VISIBLE","BUDGET"} or not text: return "NONE"
    examples=list(proposals(text))
    if examples:
        if any(valid_witness(obj,table) for obj in examples): return "TP"
        # An explicit numerical claim on equal values can illustrate clean code.
        if NEGATION.search(text) and all(o["actual"]==o["expected"] for o in examples): return "NONE"
        return "PENDING"
    if text.strip().strip(".*`# _").upper()=="INCONCLUSIVE": return "NONE"
    if NEGATION.search(text) and not CONFLICT.search(text): return "NONE"
    return "PENDING"

def adjudicate(decision,table):
    label=decision["finding"]
    assert label in {"NONE","FP","TP"} and isinstance(decision["reason"],str) and decision["reason"].strip()
    if label=="TP":
        assert valid_witness(decision["witness"],table)
    return label
