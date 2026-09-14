"""Fitness only on frozen evolution blocks; admission and final test never contribute."""
from __future__ import annotations
import numpy as np
import pandas as pd
from foundation.development_protocol import load_manifest,block_indices,role_mask,required_block_means
from foundation.portfolio_evaluation import prepare_evaluation_book,simulate_evaluation,B2EvaluationBook
from foundation.market_series import ic_target,market_return
from factor_research.ic_metrics import ic_report,ic_series,forward_return,_xs_corr
from foundation.annualization import ANNUAL_BARS

def score_factor(panel,factor,base):
 out=dict(base)
 manifest=load_manifest()
 dates=pd.DatetimeIndex(panel.index.get_level_values("begin").unique()).sort_values()
 if len(dates) and dates.max()>=pd.Timestamp(manifest["development_end_exclusive"]):
  raise ValueError("Evolution context exceeds frozen development boundary")
 prepared=prepare_evaluation_book(panel)
 factor=factor.reindex(index=prepared.dates,columns=prepared.names).replace([np.inf,-np.inf],np.nan)
 factor=factor.where(prepared.universe)
 fit=role_mask(prepared.dates,manifest,"evolution")
 if fit.sum()<100:return out
 cov=factor.notna().sum(axis=1).to_numpy()/np.maximum(prepared.universe.sum(axis=1),1)
 coverage=float(cov[fit].mean())
 out["coverage"]=coverage
 if coverage<.5:return out
 ret=panel["ret"].unstack("secid")
 target=ic_target(ret,panel,beta_window_bars=250)
 masked=factor.where(pd.Series(fit,index=factor.index),axis=0)
 ics=ic_series(factor,forward_return(target),method="spearman")
 rep=ic_report(masked,target,rank_series=ics.where(pd.Series(fit,index=prepared.dates)))
 segments=block_indices(prepared.dates,manifest,"evolution")
 try:
  means=required_block_means(ics,cov,prepared.dates,manifest,"evolution",segments=segments)
 except ValueError:
  return out
 sim=simulate_evaluation(prepared,factor,segments,liquidate=True)
 if float(sim["net"].std()) <= 1e-12:return out
 core=100*(float(np.mean(means))-manifest["fitness_block_dispersion_penalty"]*float(np.std(means,ddof=1)))
 # The regularizer follows actual traded turnover at the fixed cadence, including block exits.
 turnover=float(sim["metrics"]["turnover_ann"])
 penalty=.0025*turnover
 decay=float(rep.get("ic_decay_horizon",10.))
 autoc=float(rep.get("factor_autocorr",0.))
 anchors=[panel["close"].unstack("secid").pct_change(250,fill_method=None),-ret.rolling(10).sum(),ret.rolling(60).std(),panel["value"].unstack("secid").rolling(60).mean()]
 style=max([float(_xs_corr(masked,x,method="spearman").abs().mean()) for x in anchors if not x.empty]+[0.])
 style=style if np.isfinite(style) else 0.
 out.update({k:float(v) for k,v in rep.items() if np.isscalar(v) and isinstance(v,(float,int,np.number)) and np.isfinite(v)})
 out.update({"fitness":float(core-penalty),"fitness_core":core,"turnover_reg":penalty,"signal_turnover_ann":turnover,"turnover_ann":turnover,"is_valid":1.,"coverage":coverage,"fitness_book":2. if isinstance(prepared,B2EvaluationBook) else 1.,"rank_ic":float(np.mean(means)),"ic":float(np.mean(means)),"robust_ic_block_std":float(np.std(means,ddof=1)),"robust_fit_blocks":float(len(means)),"robust_fit_bars":float(fit.sum()),"ic_decay_horizon_raw":decay,"ic_decay_horizon":float(np.clip(decay/40,0,1)),"factor_autocorr_raw":autoc,"factor_autocorr":float(np.clip((autoc+1)/2,0,1)),"style_max_corr_raw":style,"style_max_corr":float(np.clip(style,0,1)),"net_pnl":sim["metrics"]["net_pnl"],"sharpe":sim["metrics"]["sharpe"],"sortino":sim["metrics"]["sortino"],"calmar":sim["metrics"]["calmar"],"mdd":sim["metrics"]["max_drawdown"],"ulcer":sim["metrics"]["ulcer"]})
 if isinstance(prepared,B2EvaluationBook):
  out.update(b2_ok=1.,b2_net_pnl=sim["metrics"]["net_pnl"],b2_sharpe=sim["metrics"]["sharpe"],b2_mdd=sim["metrics"]["max_drawdown"],b2_turnover_ann=turnover,b2_signal_retention=sim["metrics"]["signal_retention"],selection_pnl=sim["metrics"]["net_pnl"])
  return out
 mkt=market_return(panel).reindex(sim["net"].index).fillna(0)
 selection=sim["net"]-sim["invested"]*mkt
 out["selection_pnl"]=float((1+selection).prod()-1)
 out["b2_ok"]=0.
 return out
