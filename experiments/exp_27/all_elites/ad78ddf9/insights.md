# Factor `ad78ddf9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b5e442a2`; explore=`5da4b2fc`; inspirations=`8d485223`, `82c0bb36`

## Why this mutation
The current mechanism suffers from excessive lag due to the 60-bar EMA smoothing and static 60-bar volatility windows, as indicated by the high signal autocorrelation. I am introducing a multi-scale approach by blending a fast, 15-bar momentum-volatility proxy with the existing 60-bar liquidity flow, while replacing the rigid 60-bar EMA with a shorter 20-bar decay window to improve signal responsiveness.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.973) indicates extreme stability at the cost of agility. Mutations should reduce smoothing in DECAYLINEAR to improve RankIC (0.0079) and turnover efficiency.
- parameter_tuning: The VWAP pressure term relies on a 60-bar median vol_adj. This lag limits alpha capture during regime shifts. Consider a shorter, more adaptive volatility scaling like a 20-bar EMA of range.
- new_mechanism: Current interaction (CORR * vwap_pressure) lacks information on intraday price gaps. Incorporate overnight return (open/close) or gap-fill metrics to differentiate from pure volume-flow signals.

## Concrete changes from the parent
1. **Implemented a dual-horizon signal structure using both short-term (15-bar) and long-term (60-bar) components to capture diverse alpha regimes.** — This addresses the single-horizon lag problem by combining immediate price exhaustion signals with slower institutional flow trends, balancing agility and stability.
2. **Reduced temporal smoothing window and replaced static EMA with DECAYLINEAR(20).** — This reduces the signal lag and improves the decay horizon, directly addressing the excessive autocorrelation noted in the lineage insights.
3. **Integrated an overnight gap signal (open/close ratio) into the composite factor.** — Adding this non-price-based component diversifies the alpha drivers and reduces the signal's dependence on pure volume-price interactions, improving style diversification.

