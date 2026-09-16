"""Prepared hourly B2 replay with causal fills and a self-financing cash ledger.

Uses the existing B2 membership projection. This separate implementation leaves
historical experiment code intact. Selection and beta inputs precede the fill;
only the current open is used to decide whether an order can execute.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd

from factor_portfolio.beta_neutral import membership_weights, shrink_beta
from factor_portfolio.value_allocation import signal_weights, fund_partial
from factor_portfolio.prepared_b1 import PreparedBook, prepare_book, metric_card
from foundation.annualization import ANNUAL_BARS
from foundation.market_series import market_return
from factor_portfolio.liquidation import exit_start, close_available, terminal_state


@dataclass
class PreparedB2:
    book: PreparedBook
    beta: np.ndarray
    market: np.ndarray


def prepare_b2(panel: pd.DataFrame) -> PreparedB2:
    book = prepare_book(panel)
    returns = panel['ret'].unstack('secid').reindex(index=book.dates,columns=book.names)
    market = market_return(panel).reindex(book.dates).fillna(0.)
    # shrink_beta already shifts one bar. Do not mask it with current-bar volume.
    beta = shrink_beta(returns,market).reindex(index=book.dates,columns=book.names)
    return PreparedB2(book,beta.to_numpy(float),market.to_numpy(float))


def _fund_target(positions, nav, target, fee):
    """Solve NAV_after = NAV_before - fee * traded_notional without borrowing fees."""
    after = nav
    for _ in range(20):
        new = nav-fee*float(np.abs(target*after-positions).sum())
        if abs(new-after) < 1e-13*max(1.,nav):
            after = new
            break
        after = new
    if after <= 0:
        raise ValueError('B2 exhausted equity paying transaction fees')
    proposed = target*after
    traded = float(np.abs(proposed-positions).sum())
    paid = fee*traded
    if not np.isclose(nav-paid,after,rtol=1e-11,atol=1e-13):
        raise ValueError('B2 cash accounting did not converge')
    return proposed, after-float(proposed.sum()), paid, traded


def simulate_prepared_b2(data: PreparedB2,factor: pd.DataFrame,segments=None,*,
                         top_k=3,n_drop=2,rebalance_every=10,fee=.0003,rank_buffer=0,
                         liquidate=False,trace=False,annual_bars=ANNUAL_BARS,
                         liquidation_starts=None, weighting="membership", suspension_policy="partial"):
    if (top_k<2 or n_drop<1 or n_drop>top_k or rebalance_every<1 or not 0<=fee<.05
            or not isinstance(rank_buffer,int) or rank_buffer<0):
        raise ValueError('Invalid B2 portfolio parameters')
    if weighting not in {"membership", "signal"} or suspension_policy not in {"partial", "block"}:
        raise ValueError('Unknown weighting or suspension policy')
    b=data.book
    causal_beta=pd.DataFrame(data.beta).ffill().to_numpy()
    partial_rebalances=0;neutrality_residuals=[];unknown_frozen_beta=0;stale_frozen_beta=0
    f=factor.reindex(index=b.dates,columns=b.names).to_numpy(float,copy=True)
    f[~b.universe]=np.nan
    if segments is None:segments=[('full',np.arange(len(b.dates)))]
    nets=[];gross=[];fees=[];turns=[];indices=[];blocks=[];trades=[];positions=[]
    longs=[];shorts=[];gross_exposure=[];retention=[]
    rebalances=0;unconverged=0;untradeable=0;terminal_states=[];deferred_exit_bars=0
    for name,ix in segments:
        ix=np.asarray(ix,int)
        if not len(ix):continue
        if np.any(ix<0) or np.any(ix>=len(b.dates)) or (len(ix)>1 and not np.all(np.diff(ix)==1)):
            raise ValueError('A B2 block must be contiguous and inside the panel')
        close_from=exit_start(name,ix,liquidate,liquidation_starts)
        pos=np.zeros(len(b.names));cash=1.;held_l=set();held_s=set();start=len(nets);previous_frozen=False
        for offset,t in enumerate(ix):
            before=float(cash+pos.sum())
            long_pnl=float((np.maximum(pos,0.)*b.ret[t]).sum())/before
            short_pnl=float((np.minimum(pos,0.)*b.ret[t]).sum())/before
            gross_exposure.append(float(np.abs(pos).sum()/before))
            pos=pos*(1+b.ret[t])
            nav=float(cash+pos.sum())
            if nav<=0:raise ValueError('B2 equity is nonpositive')
            paid=0.;traded=0.;terminal=liquidate and offset>=close_from
            target=None;next_l=set(held_l);next_s=set(held_s)
            old=pos.copy() if trace else None
            if terminal:
                # Closing a tradable name must not erase a suspended long or short.
                pos,cash,paid,traded=close_available(pos,cash,b.tradeable[t],fee)
                held_l={j for j in held_l if pos[j]>1e-12}
                held_s={j for j in held_s if pos[j]<-1e-12}
                deferred_exit_bars+=int(np.any(np.abs(pos)>1e-12))
            elif offset%rebalance_every==0 and t>0:
                frozen=(np.abs(pos)>1e-12)&~b.tradeable[t]
                has_frozen=bool(frozen.any())
                untradeable+=int(has_frozen)
                if not (has_frozen and suspension_policy=="block"):
                    score=f[t-1];beta=data.beta[t]
                    live=np.isfinite(score)&np.isfinite(beta)&b.tradeable[t]
                    cand=np.flatnonzero(live)
                    # Frozen names are accounted for separately, not sold or allowed
                    # to block entry/exit of the executable sleeve.
                    frozen_ids=set(np.flatnonzero(frozen))
                    next_l-=frozen_ids;next_s-=frozen_ids
                    if len(cand)<2*top_k+(0 if has_frozen else 2):
                        target=np.zeros(len(b.names));next_l=set();next_s=set()
                    else:
                        order=cand[np.argsort(-score[cand],kind='stable')]
                        top=set(order[:top_k]);bottom=set(order[-top_k:])
                        keep_l=set(order[:top_k+rank_buffer])-bottom
                        keep_s=set(order[-(top_k+rank_buffer):])-top
                        forced={j for j in next_l|next_s if not np.isfinite(beta[j])}
                        next_l-=forced;next_s-=forced
                        def value(j):return score[j] if np.isfinite(score[j]) else -np.inf
                        out_l=sorted(next_l-keep_l,key=lambda j:(value(j),j))[:n_drop]
                        out_s=sorted(next_s-keep_s,key=lambda j:(-score[j] if np.isfinite(score[j]) else -np.inf,j))[:n_drop]
                        next_l-=set(out_l);next_s-=set(out_s)
                        for j in order:
                            if len(next_l)>=top_k:break
                            if j in top and j not in next_s:next_l.add(int(j))
                        for j in order[::-1]:
                            if len(next_s)>=top_k:break
                            if j in bottom and j not in next_l:next_s.add(int(j))
                        if (next_l!=held_l or next_s!=held_s or has_frozen or (previous_frozen and suspension_policy=="partial")
                                or weighting=="signal"):
                            if weighting=="signal":
                                proposed,ok,retained=signal_weights(next_l|next_s,score,beta,len(b.names))
                            else:
                                proposed,ok,retained=membership_weights(next_l,next_s,beta,len(b.names))
                            if ok and (np.abs(proposed).sum()>1e-12 or weighting=="signal"):
                                target=proposed;retention.append(retained)
                            else:
                                unconverged+=1
                    if target is not None:
                        if has_frozen:
                            eligible=np.zeros(len(b.names),dtype=bool)
                            eligible[list(next_l|next_s)]=True
                            risk_beta=beta.copy()
                            risk_beta[frozen]=causal_beta[t,frozen]
                            stale_frozen_beta+=int(np.any(frozen&~np.isfinite(beta)))
                            unknown_frozen_beta+=int(np.any(frozen&~np.isfinite(risk_beta)))
                            pos,cash,paid,traded=fund_partial(pos,nav,target,fee,frozen,eligible,risk_beta)
                            partial_rebalances+=1
                            weights=pos/(nav-paid)
                            dollar=abs(float(weights.sum()))
                            known=np.isfinite(risk_beta)|(np.abs(weights)<1e-12)
                            residual=max(dollar,abs(float(np.nan_to_num(risk_beta)@weights))) if known.all() else dollar
                            neutrality_residuals.append(residual)
                        else:
                            pos,cash,paid,traded=_fund_target(pos,nav,target,fee)
                        held_l,held_s=next_l,next_s
                        rebalances+=int(traded>1e-12)
                previous_frozen=has_frozen
            after=float(cash+pos.sum())
            net=after/before-1.
            if not np.isclose(net,long_pnl+short_pnl-paid/before,rtol=1e-10,atol=1e-12):
                raise ValueError('B2 return and cash ledger disagree')
            nets.append(net);gross.append(long_pnl+short_pnl);fees.append(paid/before)
            turns.append(traded/before);indices.append(t);longs.append(long_pnl);shorts.append(short_pnl)
            if trace:
                if target is not None or terminal:
                    for j in np.flatnonzero(np.abs(pos-old)>1e-12):
                        delta=float(pos[j]-old[j])
                        trades.append({'time':b.dates[t],'signal_time':None if terminal else b.dates[t-1],
                                       'symbol':str(b.names[j]),'signed_notional':delta,
                                       'fee':abs(delta)*fee,'execution_open_available':bool(b.tradeable[t,j]),
                                       'reason':'block_exit' if terminal else 'rebalance'})
                positions.append({'time':b.dates[t],'equity':after,'cash':cash,
                                  'gross':float(np.abs(pos).sum()/after),
                                  'net_exposure':float(pos.sum()/after),
                                  'holdings':{str(b.names[j]):float(pos[j]) for j in np.flatnonzero(np.abs(pos)>1e-12)}})
        state=terminal_state(name,b.dates[ix[-1]],b.names,pos,cash,liquidate)
        terminal_states.append(state)
        card=metric_card(nets[start:],annual_bars=annual_bars);card['block']=name
        card.update(liquidation_complete=state['liquidation_complete'],
                    pending_exit_count=len(state['pending_exit_symbols']))
        blocks.append(card)
    dates=b.dates[np.asarray(indices,int)]
    net=pd.Series(nets,index=dates,name='net')
    rf=b.ruonia[np.asarray(indices,int)].copy();cursor=0
    for _,ix in segments:
        if len(ix):rf[cursor]=0.;cursor+=len(ix)
    metrics=metric_card(net,rf,annual_bars=annual_bars)
    metrics.update(turnover_ann=float(np.mean(turns)*annual_bars) if turns else 0.,
                   fee_drag_ann=float(np.mean(fees)*annual_bars) if fees else 0.,
                   gross_mean=float(np.mean(gross_exposure)) if gross_exposure else 0.,
                   long_ann=float(np.mean(longs)*annual_bars) if longs else 0.,
                   short_ann=float(np.mean(shorts)*annual_bars) if shorts else 0.,
                   n_rebalances=rebalances,unconverged_rebalances=unconverged,
                   untradeable_rebalances=untradeable,
                   signal_retention=float(np.mean(retention)) if retention else 0.,
                   top_k=top_k,n_drop=n_drop,rebalance_every=rebalance_every,
                   rank_buffer=rank_buffer,weighting=weighting,suspension_policy=suspension_policy,
                   partial_rebalances=partial_rebalances,
                   partial_neutrality_residual_max=max(neutrality_residuals,default=0.),
                   partial_neutrality_unmet=sum(x>1e-6 for x in neutrality_residuals),
                   unknown_frozen_beta=unknown_frozen_beta,stale_frozen_beta=stale_frozen_beta,
                   fee=fee,annual_bars=annual_bars,
                   liquidation_requested=bool(liquidate),
                   liquidated_at_block_end=bool(liquidate and all(x['liquidation_complete'] for x in terminal_states)),
                   deferred_exit_bars=deferred_exit_bars,
                   unresolved_exit_count=sum(len(x['pending_exit_symbols']) for x in terminal_states))
    result={'terminal_states':terminal_states,'net':net,'equity':(1+net).cumprod(),'metrics':metrics,'blocks':blocks,
            'gross_returns':pd.Series(gross,index=dates),
            'fee_returns':pd.Series(fees,index=dates),'turnover':pd.Series(turns,index=dates),
            'long_returns':pd.Series(longs,index=dates),'short_returns':pd.Series(shorts,index=dates)}
    if trace:result.update(trades=trades,positions=positions)
    return result
