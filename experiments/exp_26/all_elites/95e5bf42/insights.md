# Factor `95e5bf42` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bf66cf17`; explore=`a8e837be`; inspirations=`a1d442fd`, `82485644`

## Why this mutation
I am replacing the saturated stochastic oscillator (RSV60) with a multi-factor interaction that combines microstructure (overnight gaps) with volume-price divergence (abnormal volume) and trend consistency (60-day EMA). This design directly addresses the high turnover and style-crowding issues of the parent while incorporating volatility-based filtering to mitigate drawdown.

## Insights used
- The current mechanism is a standard stochastic oscillator (RSV60) with style_max_corr=0.911, indicating it is an oversaturated momentum/reversal hybrid. Replace with a non-momentum mechanism like microstructure-based liquidity or volume-price divergence.
- Factor signal turnover (61.9) is high relative to its raw autocorrelation (0.940). Introduce a decay-weighted or smoothed component using EMA or DECAYLINEAR to stabilize signals and reduce turnover costs.
- Parkinson range volatility (high/low) is underutilized. Adding a term inversely proportional to the 20-day high-low range can filter out lottery-ticket stocks that hurt B2_net_pnl.

## Concrete changes from the parent
1. **Replaced the RSV stochastic oscillator with a composite signal comprising abnormal volume, overnight gaps, and 60-day price trends.** — Moving away from price-channel oscillators reduces style correlation and addresses the 'saturated momentum' problem identified in the insights.
2. **Added Parkinson-range volatility conditioning as a denominator for the final alpha signal.** — Normalizing by the Parkinson range helps dampen the influence of high-volatility, low-conviction stocks (lottery tickets), which improves beta-neutral book performance (B2_net_pnl).
3. **Increased signal smoothing by applying an EMA(span=40) to the final combined factor.** — Aggressive smoothing is required to lower the signal_turnover_ann, which currently imposes a heavy regularizer penalty on the fitness metric.

