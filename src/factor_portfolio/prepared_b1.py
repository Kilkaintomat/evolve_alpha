"""Prepared-array B1 backtest shared by evolution, blocked admission and final test."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from foundation.annualization import ANNUAL_BARS
from factor_portfolio.liquidation import exit_start, close_available, terminal_state
from foundation.universe import liquid_mask,has_turnover,adv_rub,BOOK_CAPITAL_RUB,PARTICIPATION,MAX_WEIGHT
from foundation.market_series import ruonia_daily_rate

@dataclass
class PreparedBook:
 dates: pd.DatetimeIndex
 names: pd.Index
 ret: np.ndarray
 universe: np.ndarray
 tradeable: np.ndarray
 caps: np.ndarray
 adv_notional: np.ndarray
 ruonia: np.ndarray

def prepare_book(panel: pd.DataFrame) -> PreparedBook:
 ret=panel["ret"].unstack("secid")
 adv_raw=adv_rub(panel).reindex(index=ret.index,columns=ret.columns)
 mask=liquid_mask(panel,prepared_adv=adv_raw).reindex(index=ret.index,columns=ret.columns,fill_value=False)
 if has_turnover(panel) and BOOK_CAPITAL_RUB>0:
  limits=adv_raw*PARTICIPATION/BOOK_CAPITAL_RUB
  caps=limits.clip(upper=MAX_WEIGHT).fillna(MAX_WEIGHT)
 else:
  limits=pd.DataFrame(1.,index=ret.index,columns=ret.columns)
  caps=limits.copy()
 caps=caps.shift(1).fillna(0.)
 adv=limits.shift(1).fillna(0.)
 opens=panel["open"].unstack("secid").reindex(index=ret.index,columns=ret.columns)
 tradeable=np.isfinite(opens)&(opens>0)
 return PreparedBook(ret.index,ret.columns,np.nan_to_num(ret.to_numpy(float),nan=0.),mask.to_numpy(bool),tradeable.to_numpy(bool),caps.to_numpy(float),adv.to_numpy(float),ruonia_daily_rate(panel).reindex(ret.index).fillna(0.).to_numpy(float))

def metric_card(net,rf=None,annual_bars=ANNUAL_BARS):
 x=np.asarray(net,float)
 if not len(x):return {"net_pnl":0.,"cagr":0.,"sharpe":0.,"max_drawdown":0.,"ulcer":0.,"calmar":0.,"sortino":0.}
 if not np.isfinite(x).all() or np.any(x<=-1):raise ValueError("Invalid portfolio return")
 path=np.cumprod(1+x);dd=1-np.r_[1.,path]/np.maximum.accumulate(np.r_[1.,path])
 sd=x.std(ddof=1) if len(x)>1 else 0.
 down=np.minimum(x,0.)
 cagr=path[-1]**(annual_bars/len(x))-1
 result={"net_pnl":float(path[-1]-1),"cagr":float(cagr),"sharpe":float(x.mean()/sd*np.sqrt(annual_bars)) if sd>1e-12 else 0.,"max_drawdown":float(dd.max()),"ulcer":float(np.sqrt(np.mean(dd[1:]**2))),"calmar":float(cagr/max(dd.max(),.01)),"sortino":float(x.mean()/np.sqrt(np.mean(down**2))*np.sqrt(annual_bars)) if np.any(down) else 0.,"n_bars":len(x)}
 if rf is not None:
  rf=np.asarray(rf,float);ex=x-rf;sd=ex.std(ddof=1) if len(ex)>1 else 0.
  result["sharpe_excess_ruonia"]=float(ex.mean()/sd*np.sqrt(annual_bars)) if sd>1e-12 else 0.
  rcagr=np.prod(1+rf)**(annual_bars/len(x))-1
  result["martin"]=float((cagr-rcagr)/max(result["ulcer"],.001))
 return result

def simulate_prepared(data: PreparedBook,factor: pd.DataFrame,segments=None,*,k=10,n_drop=1,fee=.0003,rebalance_every=10,liquidate=False,absolute_adv_cap=True,strict_execution=True,trace=False,liquidation_starts=None):
 f=factor.reindex(index=data.dates,columns=data.names).to_numpy(float,copy=True)
 f[~data.universe]=np.nan
 if segments is None:segments=[("full",np.arange(len(data.dates)))]
 nets=[];fees=[];turns=[];invested=[];indices=[];blocks=[];trades=[];positions=[];terminal_states=[];deferred_exit_bars=0
 for name,ix in segments:
  ix=np.asarray(ix,int)
  if not len(ix):continue
  if len(ix)>1 and not np.all(np.diff(ix)==1):raise ValueError("A simulated block must be contiguous")
  close_from=exit_start(name,ix,liquidate,liquidation_starts)
  pos=np.zeros(len(data.names));cash=1.;held=set();block_nets=[]
  for offset,t in enumerate(ix):
   before=float(pos.sum()+cash)
   inv=float(pos.sum())/before
   pos*=1+data.ret[t]
   paid=0.;traded=0.
   terminal=liquidate and offset>=close_from
   if terminal:
    available=data.tradeable[t] if strict_execution else np.ones(len(pos),bool)
    if trace:
     for j in sorted(held):
      if available[j]:trades.append({'time':data.dates[t],'signal_time':None,'symbol':str(data.names[j]),'side':'sell','notional':float(pos[j]),'fee':float(pos[j]*fee),'reason':'block_exit'})
    pos,cash,paid,traded=close_available(pos,cash,available,fee)
    held={j for j in held if pos[j]>1e-12}
    deferred_exit_bars+=int(bool(held))
   elif offset%rebalance_every==0 and t>0:
    scores=f[t-1]
    held_list=sorted(held,key=lambda j:-(scores[j] if np.isfinite(scores[j]) else -np.inf))
    today=[j for j in range(len(pos)) if j not in held and np.isfinite(scores[j]) and data.tradeable[t,j]]
    today.sort(key=lambda j:-scores[j])
    today=today[:max(k-len(held_list)+n_drop,0)]
    comb=sorted(held_list+today,key=lambda j:-(scores[j] if np.isfinite(scores[j]) else -np.inf))
    outside=set(comb[k:])
    sell=[j for j in reversed(held_list) if j in outside and (not strict_execution or data.tradeable[t,j])][:n_drop]
    buy=today[:min(len(sell)+k-len(held_list),len(today))]
    for j in sell:
     if trace:trades.append({'time':data.dates[t],'signal_time':data.dates[t-1],'symbol':str(data.names[j]),'side':'sell','notional':float(pos[j]),'fee':float(pos[j]*fee),'reason':'rebalance'})
     v=pos[j];cash+=v*(1-fee);paid+=v*fee;traded+=v;pos[j]=0;held.remove(j)
    if buy and cash>1e-12:
     invest=cash/len(buy)/(1+fee);eq=float(pos.sum()+cash)
     for j in buy:
      limit=min(MAX_WEIGHT*eq,data.adv_notional[t,j]) if absolute_adv_cap else data.caps[t,j]*eq
      take=min(invest,max(limit-pos[j],0.))
      if take<=1e-12:continue
      if trace:trades.append({'time':data.dates[t],'signal_time':data.dates[t-1],'symbol':str(data.names[j]),'side':'buy','notional':float(take),'fee':float(take*fee),'reason':'rebalance'})
      pos[j]+=take;cash-=take*(1+fee);paid+=take*fee;traded+=take;held.add(j)
   after=float(pos.sum()+cash)
   if trace:positions.append({'time':data.dates[t],'equity':after,'cash':float(cash),'holdings':{str(data.names[j]):float(pos[j]) for j in sorted(held)},'rebalance_due':offset%rebalance_every==0,'terminal':bool(terminal)})
   value=after/before-1
   nets.append(value);block_nets.append(value);fees.append(paid/before);turns.append(traded/before);invested.append(inv);indices.append(t)
  state=terminal_state(name,data.dates[ix[-1]],data.names,pos,cash,liquidate)
  terminal_states.append(state)
  card=metric_card(block_nets);card["block"]=name
  card.update(liquidation_complete=state['liquidation_complete'],pending_exit_count=len(state['pending_exit_symbols']))
  blocks.append(card)
 idx=data.dates[np.asarray(indices,int)]
 net=pd.Series(nets,index=idx,name="net")
 rf=data.ruonia[np.asarray(indices,int)].copy()
 cursor=0
 for _,ix in segments:
  if len(ix):rf[cursor]=0.;cursor+=len(ix)
 card=metric_card(net,rf)
 card.update({"turnover_ann":float(np.mean(turns)*ANNUAL_BARS) if turns else 0.,"fee_drag_ann":float(np.mean(fees)*ANNUAL_BARS) if fees else 0.,"liquidation_requested":bool(liquidate),"liquidated_at_block_end":bool(liquidate and all(x["liquidation_complete"] for x in terminal_states)),"deferred_exit_bars":deferred_exit_bars,"unresolved_exit_count":sum(len(x["pending_exit_symbols"]) for x in terminal_states),"capacity_uses_current_equity":bool(absolute_adv_cap),"requires_open_for_exit":bool(strict_execution)})
 result={"terminal_states":terminal_states,"net":net,"equity":(1+net).cumprod(),"fee_returns":pd.Series(fees,index=idx),"turnover":pd.Series(turns,index=idx),"invested":pd.Series(invested,index=idx),"blocks":blocks,"metrics":card}
 if trace:result.update(trades=trades,positions=positions)
 return result
