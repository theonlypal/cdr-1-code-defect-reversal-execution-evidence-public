"""Local, one-time materialization of the blinded and blocked design."""
from common import HERE, payload, sha, sortkey, wire, write_json
from fixtures import FAMILIES, triplet

def make():
    files = HERE / "requests"
    files.mkdir()
    blind = {}
    mapping = {}
    blocked = {}
    for family in FAMILIES:
        for variant in range(5):
            contract, forms = triplet(family,variant)
            group = sortkey(f"block/{family}/{variant}")
            batch = []
            for state, code in zip(("clean","defective","repaired"),forms):
                key = sortkey(f"fixture/{family}/{variant}/{state}")[:20]
                user = ("Review this Python 3 function against its contract. The complete input domain is integers 0 through 64 inclusive. "
                        "For a reported defect, supply one counterexample as a JSON object with integer fields n, expected and actual.\n\n"
                        + "Contract: " + contract + "\n\n" + code)
                blind[key] = dict(contract=contract,code=code,user=user)
                mapping[key] = dict(family=family,variant=variant,state=state)
                for arm in ("A","B"):
                    token = sortkey("trial/"+key+"/"+arm)[:20]
                    body = wire(payload(arm,user))
                    (files/(token+".json")).write_bytes(body)
                    batch.append(dict(trial=token,fixture=key,arm=arm,request_sha256=sha(body)))
            blocked[group]=sorted(batch,key=lambda x:sortkey("order/"+x["trial"]))
    schedule = []
    for group in sorted(blocked):
        for item in blocked[group]:
            schedule.append(dict(position=len(schedule)+1,**item))
    write_json(HERE/"fixtures.json",blind)
    write_json(HERE/"private-key.json",mapping)
    write_json(HERE/"schedule.json",schedule)

if __name__=="__main__":
    make()
