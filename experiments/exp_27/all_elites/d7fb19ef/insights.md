# Factor `d7fb19ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8c375afa`; explore=`2e2bb80a`; inspirations=`d5fe04cf`, `a3f09a09`

## Why this mutation
The current price-trend mechanism is overly persistent and correlates heavily with momentum. I replaced the linear price slope with a volatility-normalized microstructure pressure signal and integrated an explicit beta-residualization to align with the fitness metric's beta-neutral requirement while dampening turnover with a more responsive decay.

## Insights used
- strategy_mutation: Current mechanism (SLOPE_T of price) acts as a simple trend-follower. High factor_autocorr_raw (0.946) indicates excessive persistence, leading to high turnover_reg (0.092). Move toward mean-reverting microstructure signals.
- mechanism_shift: Incorporate overnight risk by using (open - close.shift(1)) gap behavior. Combining gap returns with intraday price action (SLOPE_T) often surfaces microstructure inefficiencies ignored by raw price slope.
- strategy_mutation: The beta-neutral book (b2_net_pnl 0.539) is outperforming the raw selection_pnl, suggesting the factor benefits from residualization. Apply explicit beta-residualization using REGBETA(ret, mkt_ret, 250) to sanitize the factor's output.

## Concrete changes from the parent
1. **Replaced simple price slope with an intraday-overnight composite signal normalized by Parkinson Range volatility.** — This transformation shifts the factor from a lagging momentum metric to a microstructure-based signal. By separating intraday and overnight components, we capture specific inefficiencies in price discovery that traditional slope filters miss.
2. **Implemented explicit beta-residualization using REGBETA.** — Explicitly removing market beta through REGBETA ensures the factor's signal is idiosyncratic and consistent with the beta-neutral book's construction, reducing unintended market exposure.
3. **Added a shorter DECAYLINEAR (20-day) smoothing with ZSCORE normalization.** — Shorter decay increases signal sensitivity to transient microstructure anomalies, while ZSCORE ensures cross-sectional stability and addresses the scaling issues often associated with additive signals.

