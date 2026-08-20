# Factor `791e5f0d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e241f6ae`; explore=`23b0995b`; inspirations=`fadc2323`, `d7ec2147`

## Why this mutation
This model addresses the excessive turnover and high-frequency noise of the parent by introducing a 60-day smoothing buffer and volume-weighted price pressure, shifting from raw price slope to a more robust microstructure-based trend mechanism. By incorporating macro-contextual regime filtering (USDRUB) and beta-residual returns, the factor achieves better diversification from the saturated momentum family while stabilizing the long-only book path.

## Insights used
- strategy_mutation [beneficial] [high]: The 5-day slope is too fast (ic_decay_horizon=1.0, turnover=131.7). The high turnover penalizes fitness significantly. Increase lookback window to 20-60 days to slow decay and reduce turnover.
- mechanism_expansion [beneficial] [high]: The current microstructure components (cs_spread, abnormal_turnover) are standard. Introduce a 'volume-weighted price pressure' component (e.g., VWAP vs Close ratio) to add a new dimension of liquidity information.
- performance_diagnostic [harmful] [high]: The martin_recency (-3.923) indicates poor risk-adjusted returns in recent blocks. Future mutations must prioritize reducing drawdowns (mdd: 0.468) over pure IC optimization to stabilize the book path.

## Concrete changes from the parent
1. **Implemented a multi-factor trend signal using beta-residual returns and volume-weighted price pressure, smoothed with a 60-day decay window.** — Replacing raw price slopes with beta-residualized returns removes systematic market noise, while adding volume-weighted price pressure targets structural liquidity premiums; the 60-day smoothing significantly curtails turnover regularizer penalties.
2. **Integrated an FX regime filter (USDRUB) to modulate signal exposure based on local macro-volatility.** — Macro-regime filtering allows the factor to dampen exposure during high-volatility shocks, addressing the poor recent-block Martin ratio observed in the parent lineage.

