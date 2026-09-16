#!/usr/bin/env python3
"""Blocked admission followed by one frozen 2023-2024 test; no later holdout."""
import os,json,hashlib,sys,html,time,argparse
from pathlib import Path
import numpy as np
import pandas as pd
from foundation.development_protocol import load_manifest,block_indices,required_block_means
from foundation.blocked_selection import block_nw_test,hourly_admission_test,fdr_mask,combinatorial_summary
from foundation.panel_loader import load_panel
from foundation.market_series import ic_target,market_return
from factor_research.ic_metrics import ic_series,forward_return
from foundation.portfolio_evaluation import prepare_evaluation_book as prepare_book,simulate_evaluation as simulate_prepared
from factor_portfolio.prepared_b1 import metric_card
from foundation.universe import liquid_mask
from foundation.quality_monitor import evaluate_code,ensemble_blend,blend_component,role_quality,quality_ratios
from alpha_pipeline.observed_engine import write_json_atomic
from foundation.cost_stress import admission_cost_stress
ROOT=Path(__file__).resolve().parents[1]

def evaluate(code,panel):
 return evaluate_code(code,panel)

def main():
 ap=argparse.ArgumentParser();ap.add_argument("--exp",type=int,required=True)
 ap.add_argument("--experiment-dir",type=Path)
 ap.add_argument("--output-dir",type=Path)
 ap.add_argument("--resume-frozen",action="store_true",help="Resume the exact saved selection without rerunning admission")
 a=ap.parse_args()
 exp=a.experiment_dir or ROOT/"experiments"/f"exp_{a.exp}"
 out=a.output_dir or exp/"robust";out.mkdir(parents=True,exist_ok=True)
 if a.resume_frozen and not (out/"frozen_selection.json").exists() and out!=exp/"robust":
  (out/"frozen_selection.json").write_bytes((exp/"robust/frozen_selection.json").read_bytes())
 if (out/"result.json").exists() and (out/"report.html").exists():print("Already completed frozen test");return
 if (out/"frozen_selection.json").exists():
  if (out/"test_result.json").exists():
   finish_report(exp,out,json.loads((out/"frozen_selection.json").read_text()),json.loads((out/"test_result.json").read_text()))
   return
  if not a.resume_frozen:
   raise RuntimeError("Selection already frozen; use --resume-frozen to resume without rerunning admission")
  frozen=json.loads((out/"frozen_selection.json").read_text())
  current=load_manifest()
  if current["sha256"]!=frozen["manifest"]["sha256"]:
   raise ValueError("Runtime manifest differs from frozen selection")
  from foundation.eval_protocol import EVAL_PROTOCOL
  if EVAL_PROTOCOL.horizon_bars!=current["horizon_bars"]:
   raise ValueError("Set the frozen horizon before importing the evaluation modules")
  os.environ["ALPHA_FITNESS_BOOK"]=frozen["fitness_book"]
  evaluate_frozen(exp,out,frozen)
  return
 meta_path=exp/"run_meta.json"
 if meta_path.exists():os.environ["ALPHA_FITNESS_BOOK"]=json.loads(meta_path.read_text())["fitness_book"]
 m=load_manifest();os.environ["ALPHA_ROBUST_PHASE"]="admission"
 panel=load_panel("train",include_warmup=True);book=prepare_book(panel)
 target=forward_return(ic_target(panel["ret"].unstack("secid"),panel,beta_window_bars=250))
 fit=block_indices(book.dates,m,"evolution");admit=block_indices(book.dates,m,"admission")
 cache=out/"cache";cache.mkdir(exist_ok=True)
 rows=[];errors=[];signatures={};seen=set()
 trials=json.loads((exp/"exp_meta.json").read_text())["programs_stored"]
 for folder in sorted((exp/"all_elites").iterdir()):
  code=(folder/"strategy.py").read_text();sha=hashlib.sha256(code.encode()).hexdigest()
  if sha in seen:continue
  seen.add(sha)
  try:
   f=evaluate(code,panel).reindex(index=book.dates,columns=book.names).where(book.universe)
   ic=ic_series(f,target,method="spearman").reindex(book.dates)
   coverage=f.notna().sum(axis=1).to_numpy()/np.maximum(book.universe.sum(axis=1),1)
   means=required_block_means(ic,coverage,book.dates,m,"evolution",segments=fit);sgn=1 if means.mean()>=0 else -1
   f=f*sgn;ic=ic*sgn
   blocks=[ic.iloc[ix].to_numpy() for _,ix in admit]
   if len(blocks)!=8 or min(np.isfinite(x).sum() for x in blocks)<30:continue
   bm=required_block_means(ic,coverage,book.dates,m,"admission",segments=admit).tolist()
   nw=hourly_admission_test(blocks,[book.dates[ix] for _,ix in admit],hourly_lags=m["selection_hourly_hac_lags"],session_lags=m["selection_session_hac_lags"]) if m.get("version",2)>=3 else block_nw_test(blocks)
   cp=combinatorial_summary(bm)
   sim=simulate_prepared(book,f,admit,liquidate=True)
   pnl=[x["net_pnl"] for x in sim["blocks"]]
   row={"id":folder.name,"code_sha256":sha,"sign":sgn,"block_ic":bm,"block_pnl":pnl,**nw,"combinatorial":cp,
        "eligible":nw["mean"]>0 and cp["positive_fraction"]>=m["selection_positive_pair_fraction"] and np.mean(np.array(bm)>0)>=m["selection_positive_block_fraction"] and np.mean(pnl)>0 and np.mean(np.array(pnl)>0)>=.5}
   stress=admission_cost_stress(book,f,admit,m)
   row.update(stress)
   row["eligible"]=bool(row["eligible"] and stress.get("stress_cost_pass",True))
   # Full precision cache, identity includes source and frozen protocol; cache belongs to this run only.
   key=hashlib.sha256((sha+m["sha256"]).encode()).hexdigest();row["cache_key"]=key
   cache_tmp=cache/f"{key}.tmp.parquet"
   f.to_parquet(cache_tmp);cache_tmp.replace(cache/f"{key}.parquet")
   aix=np.concatenate([ix for _,ix in admit]);sample=aix[np.linspace(0,len(aix)-1,64).astype(int)]
   signatures[folder.name]=f.iloc[sample].rank(axis=1,pct=True).to_numpy().ravel()
   rows.append(row)
   print("admission",folder.name,"p",nw["p"],"eligible",row["eligible"],flush=True)
  except Exception as e:
   errors.append({"id":folder.name,"error":repr(e)});print("candidate failed",folder.name,repr(e),flush=True)
 keep=fdr_mask([r["p"] for r in rows],trials,m["selection_fdr_q"],method=m.get("selection_fdr_method","bh"))
 by=fdr_mask([r["p"] for r in rows],trials,m["selection_fdr_q"],method="by")
 candidates=[]
 for r,k,b in zip(rows,keep,by):
  r["fdr_pass"]=bool(k)
  r["by_pass_diagnostic"]=bool(b)
  if k and r["eligible"]:candidates.append(r)
 candidates.sort(key=lambda r:(-r["combinatorial"]["q10"],r["id"]))
 selected=[]
 for r in candidates:
  x=signatures[r["id"]];okay=True
  for s in selected:
   y=signatures[s["id"]];ok=np.isfinite(x)&np.isfinite(y)
   c=np.corrcoef(x[ok],y[ok])[0,1] if ok.sum()>10 else 1.
   if not np.isfinite(c) or abs(c)>m["selection_max_abs_correlation"]:okay=False;break
  if okay:
   # Repeat causality at two prefixes before freezing membership.
   full=pd.read_parquet(cache/f'{r["cache_key"]}.parquet')
   code=(exp/"all_elites"/r["id"]/"strategy.py").read_text()
   for frac in [.55,.8]:
    cut=book.dates[int(len(book.dates)*frac)]
    short=panel[panel.index.get_level_values("begin")<=cut]
    got=evaluate(code,short)*r["sign"];ref=full.reindex(index=got.index,columns=got.columns)
    got=got.where(liquid_mask(short).reindex(index=got.index,columns=got.columns,fill_value=False))
    if not np.allclose(got,ref,equal_nan=True,rtol=1e-7,atol=1e-9):okay=False;break
  if okay:selected.append(r)
  if len(selected)>=m["selection_max_factors"]:break
 frozen={"fitness_book":os.environ.get("ALPHA_FITNESS_BOOK","b1"),"manifest":m,"frozen_at_utc":pd.Timestamp.now(tz="UTC").isoformat(),"n_trials":trials,"selected":selected,"weights":m.get("ensemble_blend","rank")+"; equal component weights; signs from evolution only","errors":errors,"admission_rows":rows,
         "method":"Disjoint random quarter admission, purged forward labels, 28 overlapping pairs of 8 blocks. This is blocked combinatorial stability, not 28 independent tests or retrained CPCV."}
 if selected:
  devblend=ensemble_blend([pd.read_parquet(cache/f'{r["cache_key"]}.parquet') for r in selected])
  frozen["ensemble_evolution"]=role_quality(devblend,book,target,m,"evolution")
  frozen["ensemble_admission"]=role_quality(devblend,book,target,m,"admission")
  frozen["admission_is_ratios"]=quality_ratios(frozen["ensemble_evolution"],frozen["ensemble_admission"])
 write_json_atomic(out/"frozen_selection.json",frozen)
 evaluate_frozen(exp,out,frozen)


def evaluate_frozen(exp,out,frozen):
 m=frozen["manifest"];selected=frozen["selected"]
 # Verify every frozen source before accessing reporting prices.
 for row in selected:
  code=(exp/"all_elites"/row["id"]/"strategy.py").read_text()
  if hashlib.sha256(code.encode()).hexdigest()!=row["code_sha256"]:
   raise RuntimeError("Frozen candidate changed")
 # The first access to 2023-2024 happens only after the complete selection is on disk.
 os.environ["ALPHA_ROBUST_PHASE"]="test"
 if selected:
  testpanel=load_panel("train_val",include_warmup=True);tb=prepare_book(testpanel);blend=None
  for r in selected:
   code=(exp/"all_elites"/r["id"]/"strategy.py").read_text()
   if hashlib.sha256(code.encode()).hexdigest()!=r["code_sha256"]:raise RuntimeError("Frozen candidate changed")
   f=evaluate(code,testpanel)*r["sign"];rank=blend_component(f.where(liquid_mask(testpanel)),m.get("ensemble_blend","rank"))
   blend=rank if blend is None else blend.add(rank,fill_value=0)
  blend=blend/len(selected)
  ix=np.flatnonzero((tb.dates>=pd.Timestamp(m["test_start"]))&(tb.dates<pd.Timestamp(m["test_end_exclusive"])))
  sim=simulate_prepared(tb,blend,[("test_2023_2024",ix)],liquidate=True)
  write_json_atomic(out/"terminal_positions.json",sim["terminal_states"])
  market=market_return(testpanel).reindex(sim["net"].index).fillna(0.)
  cash=pd.Series(tb.ruonia[ix],index=sim["net"].index)
  if len(market):market.iloc[0]=0.;cash.iloc[0]=0.
  curves=pd.DataFrame({"net":sim["net"],"equity":sim["equity"],"fees":sim["fee_returns"],"turnover":sim["turnover"],"imoex_equity":(1+market).cumprod(),"ruonia_equity":(1+cash).cumprod()})
  curves.to_csv(out/"test_curves.csv")
  tic=ic_series(blend,forward_return(ic_target(testpanel["ret"].unstack("secid"),testpanel,beta_window_bars=250)),method="spearman")
  # The final horizon must stay inside 2023–2024; never load 2025 to complete labels.
  safe=ix[:-int(m["horizon_bars"])-1]
  testic=float(tic.reindex(tb.dates[safe]).mean())
  testmetrics={**sim["metrics"],"rank_ic":testic if np.isfinite(testic) else None}
  stress_metrics=None
  if 'selection_stress_fee' in m:
   stressed=simulate_prepared(tb,blend,[("test_2023_2024",ix)],liquidate=True,fee=m['selection_stress_fee'])
   stress_metrics=stressed['metrics']
   pd.DataFrame({'net':stressed['net'],'equity':stressed['equity'],'fees':stressed['fee_returns']}).to_csv(out/'test_cost_stress_curves.csv')
  continuous_metrics=None
  if frozen["fitness_book"]=="b2":
   fullix=np.flatnonzero((tb.dates>=pd.Timestamp(m["development_start"]))&(tb.dates<pd.Timestamp(m["test_end_exclusive"])))
   full=simulate_prepared(tb,blend,[("full_2014_2024",fullix)],liquidate=False)
   continuous=pd.DataFrame({"net":full["net"],"equity":full["equity"],"fees":full["fee_returns"],"turnover":full["turnover"]})
   continuous.to_csv(out/"continuous_curves.csv")
   continuous_metrics={"full":full["metrics"],"test_continuation":metric_card(full["net"].loc[m["test_start"]:m["test_end_exclusive"]],annual_bars=2458)}
  result={"status":"tested_frozen_selection","selected":len(selected),"metrics":testmetrics,
          "evolution_metrics":frozen["ensemble_evolution"],"admission_metrics":frozen["ensemble_admission"],
          "test_is_ratios":quality_ratios(frozen["ensemble_evolution"],testmetrics),
          "test_data_opened":True,"test_was_used_in_previous_experiments":True,
          "terminal_states":sim["terminal_states"],
          "execution_policy":"available exits fill; suspended positions remain marked; no calendar extension"}
  if stress_metrics is not None:result.update(cost_stress_metrics=stress_metrics,borrow_cost_modeled=False)
 else:result={"status":"no_admitted_factors_cash","selected":0,"metrics":{"net_pnl":0.},"test_data_opened":False}
 if selected and continuous_metrics is not None:result["continuous"]=continuous_metrics
 result["fitness_book"]=frozen["fitness_book"]
 result["manifest_sha256"]=m["sha256"]
 write_json_atomic(out/"test_result.json",result)
 finish_report(exp,out,frozen,result)

def finish_report(exp,out,frozen,result):
 import matplotlib;matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 if result["selected"]:
  curves=pd.read_csv(out/"test_curves.csv",index_col=0,parse_dates=True)
  if (out/"continuous_curves.csv").exists():
   curves=pd.read_csv(out/"continuous_curves.csv",index_col=0,parse_dates=True)
   fig,axes=plt.subplots(2,1,figsize=(12,8),sharex=True)
   ((curves["equity"]-1)*100).plot(ax=axes[0],label="B2 PnL")
   ((curves["equity"]/curves["equity"].cummax().clip(lower=1)-1)*100).plot(ax=axes[1],label="B2 drawdown")
   for ax in axes:ax.axvline(pd.Timestamp("2023-01-01"),color="grey",ls="--");ax.legend();ax.grid(alpha=.2)
   axes[0].set(title="Frozen B2: continuous 2014–2024",ylabel="PnL, % initial capital")
   axes[1].set(ylabel="Drawdown, %");fig.tight_layout();fig.savefig(out/"continuous_equity.png");plt.close(fig)
  else:
   fig,ax=plt.subplots(figsize=(12,5));curves[["equity","imoex_equity","ruonia_equity"]].plot(ax=ax);ax.set(title="Frozen ensemble: reporting test 2023–2024",ylabel="Net equity, initial capital = 1");fig.tight_layout();fig.savefig(out/"test_equity.png");plt.close(fig)
 rows=frozen["admission_rows"]
 if rows:
  fig,ax=plt.subplots(figsize=(11,5));ax.boxplot(np.array([r["block_ic"] for r in rows]).T.T);ax.axhline(0,color="black",lw=.8);ax.set(title="Admission RankIC by historical block",xlabel="Block",ylabel="RankIC");fig.tight_layout();fig.savefig(out/"admission_blocks.png");plt.close(fig)
 import base64
 pics="".join("<figure><img style='max-width:100%' src='data:image/png;base64,"+base64.b64encode(p.read_bytes()).decode()+"'><figcaption>"+html.escape(p.name)+"</figcaption></figure>" for p in sorted((exp/"plots").glob("*.png"))+sorted(out.glob("*.png")))
 report="<html><meta charset='utf-8'><h1>Robust evolution: frozen selection</h1><p>"+html.escape(frozen["method"])+"</p><p>2023–2024 was used by previous experiments: reporting test, not a historically untouched holdout. Book is recorded in the result. Block paths are reset simulations. For B2 the main curve is one continuous 2014–2024 account; test metrics also retain a separate flat-start control.</p><pre>"+html.escape(json.dumps(result,indent=2))+"</pre>"+pics+"</html>"
 (out/"report.html").write_text(report)
 (out/"result.json").write_text(json.dumps(result,indent=2))
 print("ROBUST_POSTRUN_DONE",json.dumps(result),flush=True)

if __name__=="__main__":main()
