"""Blocked admission statistics; no 2023+ data or tuning."""
from __future__ import annotations
from itertools import combinations
import numpy as np
from scipy.stats import norm, t as student_t
import pandas as pd

def block_nw_test(blocks,lags=11,*,alternative="two-sided"):
 if alternative not in {"two-sided","greater"}:raise ValueError("Unknown alternative")
 if not isinstance(lags,(int,np.integer)) or lags<0:raise ValueError("lags must be a nonnegative integer")
 xs=[np.asarray(x,float) for x in blocks]
 xs=[x for x in xs if len(x)]
 n=sum(np.isfinite(x).sum() for x in xs)
 if n<30:return {"t":0.,"p":1.,"mean":0.}
 mean=sum(np.nansum(x) for x in xs)/n
 variance=0.
 for x in xs:
  z=np.where(np.isfinite(x),x-mean,0.)
  variance+=float(z@z)
  for lag in range(1,min(lags,len(x)-1)+1):
   variance+=2*(1-lag/(lags+1))*float(z[lag:]@z[:-lag])
 se=np.sqrt(max(variance,0.))/n
 t=mean/se if se>1e-14 else 0.
 p=norm.sf(t) if alternative=="greater" else 2*norm.sf(abs(t))
 return {"t":float(t),"p":float(p),"mean":float(mean)}


def hourly_admission_test(blocks,block_dates,*,hourly_lags=50,session_lags=5):
 """Directional inference at bar and trading-session scales, without stitching quarters.

 Direction must be fixed on training data before calling this function. The maximum
 of the two p-values requires evidence at both scales; the quarter t-test is only
 a regime-heterogeneity diagnostic because eight groups give very low power.
 """
 if len(blocks)!=len(block_dates):raise ValueError("Dates and blocks do not match")
 sessions=[]
 for x,dates in zip(blocks,block_dates):
  x=np.asarray(x,float);dates=pd.DatetimeIndex(dates)
  if len(x)!=len(dates):raise ValueError("Dates and observations do not match")
  sessions.append(pd.Series(x,index=dates).groupby(dates.normalize()).mean().to_numpy())
 bar=block_nw_test(blocks,lags=hourly_lags,alternative="greater")
 daily=block_nw_test(sessions,lags=session_lags,alternative="greater")
 means=np.array([np.nanmean(x) for x in blocks],float)
 sd=means.std(ddof=1) if len(means)>1 else 0.
 qt=float(means.mean()/sd*np.sqrt(len(means))) if sd>1e-14 else 0.
 qp=float(student_t.sf(qt,len(means)-1)) if len(means)>1 else 1.
 return {**bar,"p":max(bar["p"],daily["p"]),"p_hourly":bar["p"],
         "p_session":daily["p"],"t_session":daily["t"],"hourly_lags":hourly_lags,
         "session_lags":session_lags,"n_sessions":sum(np.isfinite(x).sum().item() for x in sessions),
         "quarter_t_diagnostic":qt,"quarter_p_diagnostic":qp,
         "p_lag11_diagnostic":block_nw_test(blocks,11,alternative="greater")["p"],
         "p_lag100_diagnostic":block_nw_test(blocks,100,alternative="greater")["p"]}

def fdr_mask(pvalues,n_trials,q=.1,*,method="bh"):
 if not 0<q<1:raise ValueError("q must lie between zero and one")
 if method not in {"bh","by"}:raise ValueError("Unknown FDR method")
 p=np.asarray(pvalues,float);p=np.where(np.isfinite(p),p,1.)
 order=np.argsort(p,kind="stable");m=max(int(n_trials),len(p))
 correction=float(np.sum(1/np.arange(1,m+1))) if method=="by" and m else 1.
 keep=p[order]<=q*np.arange(1,len(p)+1)/(max(m,1)*correction)
 out=np.zeros(len(p),bool)
 if keep.any():out[order[:np.flatnonzero(keep)[-1]+1]]=True
 return out

def combinatorial_summary(block_means,held_out=2):
 x=np.asarray(block_means,float)
 if len(x)<held_out:return {"paths":0,"positive_fraction":0.,"q10":0.,"median":0.}
 vals=np.array([x[list(pair)].mean() for pair in combinations(range(len(x)),held_out)])
 # These paths share blocks; their count is NOT an independent sample size.
 return {"paths":len(vals),"positive_fraction":float((vals>0).mean()),"q10":float(np.quantile(vals,.1)),"median":float(np.median(vals)),"independent_blocks":len(x)}
