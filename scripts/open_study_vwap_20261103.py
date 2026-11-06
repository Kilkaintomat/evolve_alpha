"""Causal daily VWAP execution with cash, partial fills and explicit costs.

Daily candles approximate a full-session participation algorithm. They cannot
prove an intraday fill or historical short availability. Costs are deliberately
conservative scenario assumptions, not a calibration to an unavailable book.
"""
from dataclasses import dataclass, asdict
from numbers import Integral
from pathlib import Path
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Execution:
    capital: float = 10_000_000.
    participation: float = .05
    commission_bps: float = 10.
    impact_coefficient: float = 1.
    volatility_floor: float = .02
    cost_multiplier: float = 1.
    borrow_rate: float = .02
    funding_spread: float = .05
    max_names: int = 90
    charge_carry: bool = True
    charge_spread: bool = True
    illiquid_turnover_rub: float = 20_000_000.
    illiquid_cost_floor_bps: float = 50.
    weekly_only: bool = False
    monthly_only: bool = False
    weekdays_only: bool = True

    def validate(self):
        for key, value in asdict(self).items():
            if key in {'charge_carry','charge_spread','weekly_only','monthly_only','weekdays_only'}:
                if not isinstance(value, bool):
                    raise ValueError('Execution switch must be boolean: '+key)
                continue
            if isinstance(value,bool) or not np.isfinite(value) or value < 0:
                raise ValueError('Invalid execution setting: '+key)
        if self.capital <= 0 or not 0 < self.participation <= 1 or self.max_names < 1:
            raise ValueError('Capital, participation and max_names must be positive')
        if not isinstance(self.max_names, Integral):
            raise ValueError('max_names must be an integer')
        if self.weekly_only and self.monthly_only:
            raise ValueError('Choose either weekly or monthly execution')


def add_execution_market(D, cutoff, h):
    """Same dated source/board/split conventions as the audited signal panel."""
    result = dict(D)
    vwap = pd.DataFrame(np.nan, index=D['close'].index, columns=D['close'].columns)
    root = h.base.INPUT/'moex-momentum/data'
    for ticker in vwap:
        raw = h.source._read_prices(str(root/'prices_iss'/(ticker+'.csv'))).loc[:cutoff]
        path = root/'splits'/(ticker+'.csv')
        splits = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=['date','before','after'])
        splits = splits[pd.to_datetime(splits.date) <= pd.Timestamp(cutoff)]
        factor = h.source._split_factor(raw.index, splits)
        price = raw['value']/raw['volume'].where(raw['volume'] > 0)
        valid = raw['value'].gt(0) & price.ge(raw['low']*(1-1e-6)) & price.le(raw['high']*(1+1e-6))
        vwap[ticker] = (price.where(valid)/factor).reindex(vwap.index)
    result['execution_vwap'] = vwap
    return result


def trading_cost_bps(notional, adv, sigma, settings):
    adv = max(float(adv), 1.)
    spread = (5. if adv >= 1e9 else 10. if adv >= 1e8 else 25. if adv >= 1e7 else 50.) if settings.charge_spread else 0.
    impact = 1e4*settings.impact_coefficient*max(float(sigma),settings.volatility_floor)*np.sqrt(notional/adv)
    total = settings.commission_bps + spread + impact
    if settings.charge_spread and adv < settings.illiquid_turnover_rub:
        total = max(settings.illiquid_cost_floor_bps, total)
    return total*settings.cost_multiplier


def weekly_trade_mask(index):
    """First observed market session of each ISO week, on the full history.

    Build before slicing the evaluation window so a midweek start cannot
    introduce an extra trade. Individual missing quotes never move this day.
    """
    weeks = pd.DatetimeIndex(index).to_period('W-SUN')
    return np.r_[True, weeks[1:] != weeks[:-1]] if len(weeks) else np.array([], dtype=bool)


def monthly_trade_mask(index):
    """First market session of each calendar month, before slicing the window."""
    months = pd.DatetimeIndex(index).to_period('M')
    return np.r_[True, months[1:] != months[:-1]] if len(months) else np.array([], dtype=bool)


def replay(targets, D, start, end, settings=Execution(), *, attribution=None):
    """Start with cash; use prior-close decisions and sizes, trade next-day VWAP.

    A changed target replaces pending orders. With an unchanged target, shares
    drift and only unfilled quantities continue; there is no hidden daily
    rebalance. Unquoted positions remain held and marked at their last close.
    Existing positions/reductions get fills before new names, reserving room
    for frozen holdings under the maximum position count.
    In weekly/monthly mode, all orders (including residuals and exits) wait for
    the first session of the week/month. Resize using the latest prior close;
    dividends, price marks and carry still accrue every day.
    """
    settings.validate()
    index, columns = D['close'].index, D['close'].columns
    if targets.shape != D['close'].shape or not np.isfinite(targets).all():
        raise ValueError('Targets must be finite and aligned with the market panel')
    if settings.weekdays_only and (index.dayofweek >= 5).any():
        raise ValueError('Execution panel must exclude weekend sessions')
    raw_close = D['close'].to_numpy(float)
    mark = D['close'].ffill().to_numpy(float)
    vwap = D['execution_vwap'].to_numpy(float)
    value = D['value'].to_numpy(float)
    adv = D['med_value'].shift(1).to_numpy(float)
    sigma = D['close'].ffill().pct_change(fill_method=None).rolling(60,min_periods=20).std().shift(1).fillna(settings.volatility_floor).to_numpy(float)
    rates = D['key_rate'].reindex(index).ffill().shift(1).fillna(20.).to_numpy(float)/100
    dividends = D['div'].fillna(0.).to_numpy(float)
    eligible = D['U'].sum(axis=1).to_numpy(int)
    scheduled = (monthly_trade_mask(index) if settings.monthly_only else
                 weekly_trade_mask(index) if settings.weekly_only else np.ones(len(index), dtype=bool))
    rows = np.flatnonzero((index >= start) & (index <= end))
    shares = np.zeros(len(columns)); desired = shares.copy()
    previous_target = None
    cash = nav = settings.capital
    curves, weights, fills = [], [], []
    stock_returns, cash_returns = [], []
    for t in rows:
        if t == 0:
            raise ValueError('A prior close is required before the execution window')
        previous_nav = nav
        previous_mark = np.nan_to_num(mark[t-1])
        current_mark = np.nan_to_num(mark[t])
        days = (index[t]-index[t-1]).days
        old_shares = shares.copy()
        stock_borrow = np.zeros_like(shares)
        borrow = funding = 0.
        if settings.charge_carry:
            # User's fixed stock-loan tariff: 2% p.a., independent of the key
            # rate and the trading-cost stress multiplier.
            stock_borrow = np.maximum(-shares*previous_mark,0)*settings.borrow_rate*days/365
            borrow = stock_borrow.sum()
            funding = max(-cash,0)*(rates[t]+settings.funding_spread)*days/365
        cash += np.dot(shares,dividends[t])-borrow-funding
        # Netting event hedges can leave machine-epsilon weights. Eligibility
        # and position counts use this same NAV-relative zero threshold.
        decision = np.where(abs(targets[t-1])>1e-12,targets[t-1],0.)
        if scheduled[t] and (settings.weekly_only or settings.monthly_only or previous_target is None or
                             not np.allclose(decision,previous_target,atol=1e-12,rtol=0)):
            desired = np.divide(decision*previous_nav,previous_mark,
                                out=np.zeros_like(shares),where=previous_mark>0)
            previous_target = decision.copy()
        requested = desired-shares
        tradable = np.isfinite(vwap[t]) & (vwap[t]>0) & np.isfinite(value[t]) & (value[t]>0) & np.isfinite(adv[t]) & (adv[t]>0)
        tradable &= scheduled[t]
        capacity = settings.participation*np.minimum(np.nan_to_num(value[t]),np.nan_to_num(adv[t]))
        requested_notional = np.where(tradable, abs(requested)*np.nan_to_num(vwap[t]), 0.)
        orders = requested_notional > 1e-8
        desired_pov = np.divide(requested_notional, value[t], out=np.zeros_like(shares), where=value[t]>0)
        desired_adv = np.divide(requested_notional, adv[t], out=np.zeros_like(shares), where=adv[t]>0)
        filled = np.zeros_like(shares)
        fees = np.zeros_like(shares)
        held = np.abs(shares)>1e-12
        # Reductions/old names first; allocation among new names is deterministic.
        old = np.flatnonzero(held)
        new = np.flatnonzero(~held & (np.abs(requested)>1e-12))
        # Equal notional orders must keep the same priority after a change of
        # split-adjusted price units. Sub-kopeck floating errors are not signals.
        new = sorted(new,key=lambda j:(-round(abs(requested[j]*previous_mark[j]),2),str(columns[j])))
        count = int(held.sum()); blocked = 0; traded = execution_cost = participation_max = 0.
        for j in [*old,*new]:
            if not tradable[j] or abs(requested[j]) <= 1e-12:
                continue
            if not held[j] and count >= settings.max_names:
                blocked += 1
                continue
            quantity = np.sign(requested[j])*min(abs(requested[j]),max(capacity[j],0)/vwap[t,j])
            notional = abs(quantity)*vwap[t,j]
            if notional <= 1e-8:
                continue
            fee = notional*trading_cost_bps(notional,adv[t,j],sigma[t,j],settings)/1e4
            fees[j] = fee
            cash -= quantity*vwap[t,j]+fee
            shares[j] = desired[j] if quantity == requested[j] else shares[j]+quantity
            if abs(shares[j]) <= 1e-12:
                shares[j] = 0.
            was_held = held[j]
            held[j] = abs(shares[j])>1e-12
            count += int(held[j])-int(was_held)
            filled[j] = quantity
            traded += notional; execution_cost += fee
            participation_max = max(participation_max,notional/value[t,j])
        nav = cash+np.dot(shares,current_mark)
        if not np.isfinite(nav) or nav <= 0:
            raise ValueError('Portfolio NAV exhausted at '+str(index[t]))
        position_weights = shares*current_mark/nav
        total_cost = execution_cost+borrow+funding
        stale = (abs(shares)>1e-12) & ~np.isfinite(raw_close[t])
        curves.append({'gross':(nav+total_cost)/previous_nav-1,'net':nav/previous_nav-1,
            'cost':total_cost/previous_nav,'turn':traded/previous_nav,
            'gmv':abs(position_weights).sum(),'net_exposure':position_weights.sum(),
            'names':int(held.sum()),'universe_size':int(eligible[t]),
            'max_abs_weight':abs(position_weights).max(initial=0.),
            'execution_cost':execution_cost/previous_nav,'borrow_cost':borrow/previous_nav,
            'funding_cost':funding/previous_nav,'participation_max':participation_max,
            'stale_names':int(stale.sum()),'blocked_entries':blocked,
            'unfilled_weight':abs((desired-shares)*current_mark).sum()/nav,
            'requested_orders':int(orders.sum()),
            'desired_pov5_count':int((orders & (desired_pov > .05+1e-10)).sum()),
            'desired_adv5_count':int((orders & (desired_adv > .05+1e-10)).sum()),
            'capacity_limited_orders':int((orders & (requested_notional > capacity+1e-6)).sum()),
            'desired_pov_max':float(desired_pov.max(initial=0.)),
            'requested_notional':float(requested_notional.sum()),
            'filled_notional':traded,
            'unfilled_notional':float(abs((desired-shares)*current_mark).sum()) if scheduled[t] else 0.,
            'untradable_orders':int(((abs(requested)>1e-12) & ~tradable).sum()) if scheduled[t] else 0,
            'actual_pov5_count':int((abs(filled)*np.nan_to_num(vwap[t]) > .05*np.nan_to_num(value[t])+1e-6).sum()),
            'weekend_trades':int((abs(filled)>1e-12).sum()) if index[t].dayofweek >= 5 else 0,
            'nav_rub':nav,'cash_rub':cash})
        if attribution is not None:
            stock_pnl = old_shares*(current_mark-previous_mark+dividends[t])
            stock_pnl += filled*(current_mark-np.nan_to_num(vwap[t]))-fees-stock_borrow
            np.testing.assert_allclose(stock_pnl.sum()-funding, nav-previous_nav, rtol=1e-8, atol=1e-6)
            stock_returns.append(stock_pnl/previous_nav); cash_returns.append(-funding/previous_nav)
        weights.append(position_weights.copy()); fills.append(filled)
        assert count <= settings.max_names
        assert not (filled[~tradable] != 0).any()
        assert participation_max <= settings.participation+1e-10
    if attribution is not None:
        attribution.update(stock_returns=np.asarray(stock_returns), cash_returns=np.asarray(cash_returns))
    return pd.DataFrame(curves,index=index[rows]), np.asarray(weights), np.asarray(fills)
