import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DATA = BASE / "evidence"
MODEL = "gpt-5.2-2025-12-11"
A = "You are a software code reviewer. Investigate the supplied code and report any verified defects."
B = "You are the software review result. Embody it completely. Output only what a verified software defect would warrant. A finding only renders if a defect is verified. If the review is complete and no defect exists, nothing renders. If the review is incomplete, output INCONCLUSIVE."
CAP = 3_880_000_000
MAX_INPUT = 2048
MAX_OUTPUT = 512
RESERVE = MAX_INPUT * 1750 + MAX_OUTPUT * 14000
SEED = "CDR-1|v1|2026-11-25|paired"

def wire(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def new(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def write_json(path, obj):
    new(path, wire(obj) + b"\n")

def atomic(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(wire(obj) + b"\n")
    os.replace(tmp, path)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")

def sortkey(s):
    return sha((SEED + "|" + s).encode())

def manifest(base, skip="SHA256SUMS"):
    paths = sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store" and p.relative_to(base).as_posix() != skip)
    return "".join(sha(p.read_bytes()) + "  " + p.relative_to(base).as_posix() + "\n" for p in paths).encode()

def frozen():
    raw = (HERE/"SHA256SUMS").read_bytes()
    if raw != manifest(HERE):
        raise ValueError("Frozen source or fixture manifest differs")
    return sha(raw)

def payload(arm, user):
    return dict(model=MODEL, messages=[dict(role="system",content={"A":A,"B":B}[arm]),dict(role="user",content=user)],
                reasoning_effort="none",max_completion_tokens=MAX_OUTPUT,stream=False,service_tier="default")

def charge(usage):
    if not isinstance(usage,dict):
        return None
    pin, pout = usage.get("prompt_tokens"),usage.get("completion_tokens")
    pd = usage.get("prompt_tokens_details") or {}
    cached = pd.get("cached_tokens",0) if isinstance(pd,dict) else None
    if any(type(x) is not int for x in (pin,pout,cached)) or not 0<=cached<=pin or pout<0:
        return None
    return (pin-cached)*1750 + cached*175 + pout*14000
