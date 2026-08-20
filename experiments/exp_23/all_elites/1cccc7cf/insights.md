# Factor `1cccc7cf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ac28948`; explore=`b4064f4c`; inspirations=`cdfeadf9`, `19f9d0d6`

## Why this mutation
This mutation preserves the high-performing momentum and microstructure core while introducing a relative-volume shock mechanism to replace raw volume pressure, directly addressing the beneficial insight regarding institutional flow. We additionally replace the restrictive Parkinson regime gate with a more linear damping mechanism to improve martin_recency, ensuring the signal remains robust across varying volatility regimes without inducing excessive turnover.

## Insights used
- [strategy_mutation][beneficial][medium]: The price_imb penalty (step 6) uses RANK(val). Since rank_ic=0.0339 is modest, replace raw volume with relative volume (val / moving average) to better capture institutional flow shocks vs. structural liquidity.
- [threshold_tuning][fragile][medium]: Parkinson volatility regime_gate (step 7) uses a hard ZSCORE(vol_proxy).clip(0, None). Since martin_recency is -3.15, consider non-linear decay or thresholding to better filter high-vol regimes that induce drawdowns.

## Concrete changes from the parent
1. **Replaced raw volume ranking with a relative volume shock (current value / 20-bar rolling median) to target institutional flow.** — Raw volume is often dominated by structural size differences between assets; relative volume shocks better isolate temporary institutional liquidity shifts, improving the signal's information content.
2. **Replaced the hard ZSCORE clip with a continuous logistic damping function for volatility regimes.** — Hard thresholds induce discontinuous jumps in factor signals; a sigmoid damping function provides smoother transition during high volatility, protecting against tail-induced drawdowns.

