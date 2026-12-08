"""One private spending ledger shared by pre-run generation, evolution and HTTP retries."""
from decimal import Decimal, ROUND_CEILING
import json
import os
from pathlib import Path
import sqlite3
import time

# OpenRouter's max_price is expressed in USD per million tokens. Text-only trials
# use an upper bound of a full model context even when the actual prompt is short.
PRICE = {"prompt": 0.35, "completion": 1.2, "request": 0}
MODEL = "deepseek/deepseek-v4.1-flash-1017"
CONTEXT = 1048576


def enabled():
    return bool(os.environ.get("NABLA_TRIAL_BUDGET"))


def provider_options():
    return {"provider": {"max_price": PRICE}}


def microdollars(amount):
    return int((Decimal(str(amount))*1_000_000).to_integral_value(rounding=ROUND_CEILING))


def initialize(path, limit, reserve):
    if path.exists(): raise ValueError("Existing budget cannot be reset")
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE config (limit_micro INTEGER NOT NULL, opening_reserve INTEGER NOT NULL)")
        db.execute("CREATE TABLE requests (id TEXT PRIMARY KEY, model TEXT, reserved INTEGER NOT NULL, charged INTEGER, at REAL NOT NULL)")
        db.execute("INSERT INTO config VALUES (?,?)",(microdollars(limit),microdollars(reserve)))


def reserve(ident,payload,url):
    if not enabled(): return
    if str(url)!="https://openrouter.ai/api/v1/chat/completions" or payload.get("model")!=MODEL or payload.get("provider")!=provider_options()["provider"]:
        raise ValueError("Priced route differs from the campaign")
    limit=payload.get("max_completion_tokens",payload.get("max_tokens"))
    if type(limit) is not int or not 1<=limit<=12000: raise ValueError("Missing or excessive output limit")
    if any(k in payload for k in ("plugins","audio","images","modalities","models")): raise ValueError("Unexpected paid modality")
    ceiling=int(Decimal(CONTEXT)*Decimal(str(PRICE["prompt"])) + Decimal(limit)*Decimal(str(PRICE["completion"])))+2
    path=Path(os.environ["NABLA_TRIAL_BUDGET"])
    if not path.is_file(): raise ValueError("Campaign ledger missing")
    with sqlite3.connect(f"file:{path}?mode=rw",uri=True,timeout=12) as db:
        db.execute("BEGIN IMMEDIATE")
        cap,previous=db.execute("SELECT limit_micro,opening_reserve FROM config").fetchone()
        used=db.execute("SELECT COALESCE(SUM(COALESCE(charged,reserved)),0) FROM requests").fetchone()[0]
        if ceiling+previous+used>cap:
            marker=path.with_suffix(".exhausted")
            marker.touch()
            raise ValueError("Campaign price cap reached with in-flight reservations")
        db.execute("INSERT INTO requests VALUES(?,?,?,NULL,?)",(ident,MODEL,ceiling,time.time()))


def settle(ident,usage):
    if not enabled() or not isinstance(usage,dict) or usage.get("cost") is None: return
    cost=microdollars(usage["cost"])
    if cost<0: raise ValueError("Negative provider charge")
    path=Path(os.environ["NABLA_TRIAL_BUDGET"])
    with sqlite3.connect(f"file:{path}?mode=rw",uri=True,timeout=12) as db:
        db.execute("UPDATE requests SET charged=? WHERE id=? AND charged IS NULL",(cost,ident))
