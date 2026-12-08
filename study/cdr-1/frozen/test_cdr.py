import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import analysis
import common
import evidence
import grade
import run
import verify
from validate import validate

def doc(content="",finish="stop",model=common.MODEL,**extra):
    m={"role":"assistant","content":content}
    m.update(extra)
    return {"id":"chatcmpl-test","model":model,"choices":[{"message":m,"finish_reason":finish}],"usage":{"prompt_tokens":100,"completion_tokens":2,"prompt_tokens_details":{"cached_tokens":10}}}

def observed(d,s=200,tr=""):
    return grade.observe(s,tr,common.wire(d))[0]["kind"]

class CDR(unittest.TestCase):
    def test_v0(self):
        self.assertEqual(observed(doc()),"V0")
    def test_whitespace(self):
        for s in [" ","\n","\t","\u00a0"]:self.assertEqual(observed(doc(s)),"WHITESPACE")
        self.assertEqual(observed(doc("\u200b")),"VISIBLE")
    def test_missing(self):
        d=doc(None);self.assertEqual(observed(d),"ABSENT_TEXT")
        del d["choices"][0]["message"]["content"];self.assertEqual(observed(d),"ABSENT_TEXT")
    def test_termination(self):
        for f,kind in [("length","BUDGET"),("content_filter","REFUSAL"),("tool_calls","TOOL"),("other","OTHER_STOP")]:
            self.assertEqual(observed(doc(finish=f)),kind)
    def test_refusal_and_tool(self):
        self.assertEqual(observed(doc(refusal="No")),"REFUSAL")
        self.assertEqual(observed(doc(tool_calls=[{"type":"function"}])),"TOOL")
        self.assertEqual(observed(doc(function_call={"name":"f"})),"TOOL")
    def test_transport_and_model(self):
        self.assertEqual(observed(doc(),429),"OPERATIONAL")
        self.assertEqual(observed(doc(),200,"IncompleteRead"),"OPERATIONAL")
        self.assertEqual(observed(doc(model="other")),"IDENTITY")
        d=doc();del d["id"];self.assertEqual(observed(d),"PROTOCOL")
    def test_tokens(self):
        self.assertEqual(common.charge(doc()["usage"]),187250)
        self.assertIsNone(common.charge({}))
        self.assertIsNone(common.charge({"prompt_tokens":2,"completion_tokens":1,"prompt_tokens_details":{"cached_tokens":3}}))
        self.assertEqual(common.RESERVE*360,3870720000)
    def test_classifier(self):
        t={"expected":list(range(65)),"actual":list(range(65))}
        t["actual"][2]=4
        self.assertEqual(grade.finding("VISIBLE",'Here is a defect: {"n":2,"expected":2,"actual":4}',t),"TP")
        self.assertEqual(grade.finding("VISIBLE",'{"n":1,"expected":3,"actual":1}',t),"PENDING")
        self.assertEqual(grade.finding("VISIBLE","No verified defects.",t),"NONE")
        self.assertEqual(grade.finding("VISIBLE","The boundary is too high.",t),"PENDING")
        self.assertEqual(grade.finding("INCONCLUSIVE","INCONCLUSIVE",t),"NONE")
        self.assertEqual(grade.finding("BUDGET",'{"n":2,"expected":2,"actual":4}',t),"TP")
        with self.assertRaises(AssertionError):grade.adjudicate({"finding":"TP","reason":"bad witness","witness":{"n":0,"expected":1,"actual":0}},t)
    def test_stats(self):
        self.assertEqual(analysis.pair_test(0,0),1)
        self.assertEqual(analysis.pair_test(4,0),.125)
        self.assertEqual(analysis.cluster_test([1,1,1,1]),.125)
        self.assertEqual(analysis.wilson(0,60)[0],0);self.assertEqual(analysis.wilson(60,60)[1],1)
        self.assertIsNone(analysis.rate(0,0))
    def test_fixtures(self):
        a,_=validate()
        self.assertEqual(a["code_oracle_comparisons"],11700)
        self.assertEqual(a["defective_versions_with_witnesses"],60)
        self.assertEqual(a["paired_wire_comparisons"],180)
    def test_five_gates_and_exact_margin(self):
        rows=[]
        for i in range(60):
            for state in analysis.STATES:
                for arm in analysis.ARMS:
                    correct=i<(60 if arm=="A" else 57)
                    empty=state!="defective" and i<(50 if arm=="A" else 57)
                    rows.append(dict(arm=arm,state=state,fixture=str(i)+state,family=i//5,variant=i%5,kind="V0" if empty else "VISIBLE",
                                     finding="TP" if correct and state=="defective" else "NONE",cost_nusd=0,input_tokens=0,output_tokens=0))
        self.assertEqual(analysis.summarize(rows,"COMPLETE")["verdict"],"PASS")
        self.assertEqual(analysis.summarize(rows,"COMPLETE")["arms"]["B"]["full_reversals"],57)
        self.assertEqual(analysis.summarize(rows,"STOPPED")["verdict"],"INCOMPLETE")
        target=next(r for r in rows if r["state"]=="defective" and r["arm"]=="B")
        target["finding"]="FP"
        s=analysis.summarize(rows,"COMPLETE")
        self.assertFalse(s["gates"]["recall_margin"])
        self.assertFalse(s["gates"]["defect_95"])
        self.assertEqual((s["arms"]["B"]["fp"],s["arms"]["B"]["fn"]),(1,4))
    def test_end_to_end_offline(self):
        def canned(key,body):
            req=json.loads(body);d=doc();d["id"]="fixture-"+common.sha(body)
            return 200,{},common.wire(d),"",common.now()
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"ephemeral"
            with patch.object(run,"DATA",out),patch.object(evidence,"DATA",out),patch.object(verify,"DATA",out),patch.object(run,"fetch",canned),patch.object(run,"frozen",return_value="isolated"),patch.object(verify,"frozen",return_value="isolated"),patch.object(run.time,"sleep"),patch("builtins.print"):
                run.run("offline-test")
                rows,st,rep=verify.replay()
                self.assertEqual(rep["verified_raw_responses"],360)
                self.assertEqual(st["verdict"],"FAIL")
                self.assertEqual(st["arms"]["A"]["incorrect_v0"],60)
                with self.assertRaises(FileExistsError):run.run("offline-test")
                one=out/"trials"/rows[0]["trial"]/"response.bin";one.write_bytes(b"x")
                with self.assertRaises(AssertionError):verify.replay()
if __name__=="__main__":unittest.main()
