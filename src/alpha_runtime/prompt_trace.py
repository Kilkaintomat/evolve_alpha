"""Opt-in attempt accounting. Record payloads in the owner's private experiment directory."""
from contextvars import ContextVar
import json
import os
from pathlib import Path
import time
from uuid import uuid4

import httpx

from alpha_runtime.prompt_pack import DATE, PROTECTED
from alpha_runtime import prompt_budget

mutation_id = ContextVar("prompt_mutation_id", default=None)


def record(name, value):
    path=Path(os.environ["NABLA_PROMPT_TRACE"])/name
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        json.dump(value,f,ensure_ascii=False)


def before(request):
    if str(request.url).rstrip("/")!=os.environ["NABLA_APPROVED_BASE_URL"].rstrip("/")+"/chat/completions":
        raise ValueError("Unexpected destination for prompt trial")
    payload=json.loads(request.content)
    if payload.get("model")!=os.environ["NABLA_APPROVED_MODEL"]: raise ValueError("Unexpected mutation model")
    text=json.dumps(payload.get("messages",[]),ensure_ascii=False)
    ident=uuid4().hex
    request.extensions["nabla_attempt"]=ident
    request.extensions["nabla_start"]=time.monotonic()
    info=dict(attempt_id=ident,request_id=mutation_id.get(),pack_id=os.environ["NABLA_PACK_ID"],at=time.time())
    if DATE.search(text) or PROTECTED.search(text):
        record(ident+".blocked.json",{**info,"reason":"restricted material in assembled messages"})
        raise ValueError("Restricted material in assembled messages")
    prompt_budget.reserve(ident,payload,request.url)
    record(ident+".request.json",{**info,"payload":payload})


def after(response):
    req=response.request
    ident=req.extensions["nabla_attempt"]
    try: data=response.json()
    except ValueError: data={}
    prompt_budget.settle(ident,data.get("usage"))
    record(ident+".response.json",dict(status=response.status_code,actual_model=data.get("model"),
        usage=data.get("usage"),choices=data.get("choices"),error_type=(data.get("error") or {}).get("type") if isinstance(data.get("error"),dict) else None,
        seconds=time.monotonic()-req.extensions["nabla_start"]))


def clients():
    def received(resp):
        resp.read()
        after(resp)
    async def sending(req): before(req)
    async def areceived(resp):
        await resp.aread()
        after(resp)
    return dict(http_client=httpx.Client(event_hooks={"request":[before],"response":[received]}),
                http_async_client=httpx.AsyncClient(event_hooks={"request":[sending],"response":[areceived]}))
