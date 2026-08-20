# Factor `947d3462` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a0fe1db4`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `79276123`

## Why this mutation
I have stabilized the extremely high turnover observed in recent lineage by replacing the aggressive EMA(252) with a more responsive, volume-decayed trend mechanism and incorporated a regime-gate to address the poor risk-adjusted returns of the previous iterations. By splitting the return decomposition into overnight/intraday segments and applying a liquidity-sensitive filter, the factor better isolates idiosyncratic alpha while respecting turnover constraints.

## Insights used
- strategy_mutation: Factor turnover is too high (146.5). The 252-day EMA smoothing is insufficient at suppressing churn. Reduce sensitivity by using persistent rolling median estimators or longer-term trend decay.
- strategy_mutation: Incorporate overnight-intraday gap reversal as a separate mechanism. The current approach adds them linearly; split them to exploit the different information horizons of overnight gaps vs intraday trends.
- policy_bias_optimization: The beta-neutral book (b2_net_pnl=0.20) outperforms the primary fitness (negative), suggesting the signal captures idiosyncratic alpha well but suffers from suboptimal scaling or noise in the long-only construction.

## Concrete changes from the parent
1. **Implemented a volume-weighted return trend signal using a rolling 30-day window and a responsive EMA.** — Replacing the noisy 60-day correlation with a volume-weighted trend capture reduces microstructure noise and provides a more stable foundation for idiosyncratic alpha.
2. **Added an explicit split for overnight and intraday return components with differential weights.** — Overnight and intraday returns carry distinct information; treating them separately allows the model to capture the mean-reversion characteristics of the overnight gap differently than the intraday drift.
3. **Integrated a liquidity-gate using the inverse of turnover, scaled by a market volatility dampener.** — Using 1/turnover as a weight penalizes crowded, illiquid names that typically exhibit high noise, while the market volatility gate prevents aggressive positioning during regime shifts.

