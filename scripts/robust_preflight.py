#!/usr/bin/env python3
"""Fail before creating a run if its protocol or the mutation service is unavailable."""
import os,json,sys
from pathlib import Path
from dotenv import load_dotenv
from foundation.development_protocol import load_manifest
ROOT=Path(__file__).resolve().parents[1]
def main():
 m=load_manifest()
 assert os.environ.get("ALPHA_ROBUST_PROTOCOL")=="1"
 assert os.environ.get("ALPHA_FITNESS_PARTITION")=="train"
 assert os.environ.get("ALPHA_ROBUST_PHASE")=="evolution"
 assert os.environ.get("ALPHA_TK_REBALANCE")==str(m["rebalance_bars"])
 assert os.environ.get("ALPHA_EVAL_HORIZON_BARS")==str(m["horizon_bars"])
 assert m["development_end_exclusive"]=="2022-01-01"
 for key in ["TMPDIR","XDG_CACHE_HOME","MPLCONFIGDIR","TMUX_TMPDIR"]:
  path=Path(os.environ[key]).resolve()
  assert path.is_relative_to(ROOT),f"{key} must stay inside isolated repository"
  path.mkdir(parents=True,exist_ok=True)
 load_dotenv(ROOT/".env")
 from langchain_openai import ChatOpenAI
 if os.environ.get("ALPHA_LLM_COST_LEDGER"):
  from alpha_pipeline.llm_cost import AccountedChatOpenAI as ChatOpenAI
 model_name=os.environ.get("ALPHA_LLM_MODEL", "google/gemini-3.1-flash-lite")
 caps={"google/gemini-3.1-flash-lite":(.25,1.5),"google/gemini-3-flash-preview":(.5,3.),"google/gemini-3.8-flash":(.75,3.75)}
 if model_name not in caps:raise ValueError("Model has no registered price cap")
 extra={"reasoning":{"effort":"low"},"provider":{"max_price":{"prompt":caps[model_name][0],"completion":caps[model_name][1]}}}
 status={"manifest_sha256":m["sha256"],"epochs":m.get("planned_epochs",20),"checked_at_utc":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()}
 try:
  print("LLM_PREFLIGHT_BEGIN",flush=True)
  model=ChatOpenAI(model=model_name,extra_body=extra,api_key=os.environ["OPENAI_API_KEY"],base_url="https://openrouter.ai/api/v1",max_tokens=12000,timeout=40,max_retries=0)
  if not os.environ.get("OPENAI_PROXY") or model.openai_proxy!=os.environ["OPENAI_PROXY"]:
   raise RuntimeError("Explicit primary LLM proxy is required")
  import asyncio
  reply=asyncio.run(model.ainvoke("Reply OK."))
  if not reply.content:raise RuntimeError("Mutation service returned empty content")
  print("LLM_PLAIN_RESPONSE_OK",flush=True)
  from gigaevo.llm.agents.mutation import MutationStructuredOutput
  structured=ChatOpenAI(model=model_name,extra_body=extra,api_key=os.environ["OPENAI_API_KEY"],base_url="https://openrouter.ai/api/v1",max_tokens=12000,timeout=60,max_retries=0)
  mutation=asyncio.run(structured.with_structured_output(MutationStructuredOutput).ainvoke("Create a minimal Python mutation: def entrypoint(panel): return panel['close'].unstack('secid').rank(axis=1,pct=True). Describe it as a connectivity test. No markdown."))
  compile(mutation.code,"<preflight>","exec")
  status.update(status="ready",model=model_name,primary_proxy_verified=True,structured_mutation_verified=True)
 except Exception as e:
  # Server authorization failures are surfaced; never bypass or endlessly retry them.
  reason=str(e).replace(os.environ.get("OPENAI_PROXY","__not_present__"),"[primary proxy]")
  status.update(status="blocked_mutation_service",error_type=type(e).__name__,reason=reason[:800])
  (ROOT/"reports/launch_status.json").write_text(json.dumps(status,indent=2))
  print(json.dumps(status,ensure_ascii=False));return 2
 (ROOT/"reports/launch_status.json").write_text(json.dumps(status,indent=2))
 print("ROBUST_PREFLIGHT_OK",m["sha256"]);return 0
if __name__=="__main__":sys.exit(main())
