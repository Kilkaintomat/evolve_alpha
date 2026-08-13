# Factor `9c99c67c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dfd77f5a`; explore=`b46e361e`; inspirations=`8c87db97`, `adbfc280`

## Why this mutation
I am introducing a regime-switching mechanism based on USDRUB and Brent volatility to dampen signals during unstable market transitions, addressing the martin_recency inconsistency. Additionally, I am replacing the aggressive Parkinson gate with a smoother, linear liquidity-weighted rank to improve universe coverage and reduce turnover.

## Insights used
- [strategy_mutation][beneficial][medium]: The gap_signal (overnight vs intraday) is promising. Decouple it further by using overnight volatility (open/prev_close) vs intraday (close/open) to capture specific microstructure regimes instead of simple ZSCORE.
- [policy_bias][beneficial][medium]: The macro_gate based on USDRUB volatility is well-conceived. Extend this to include Brent oil price regime conditions, as Russian market liquidity is heavily dependent on commodity trends.
- [performance_bottleneck][fragile][high]: Martin_recency is -1.626, indicating inconsistent performance across blocks. Use a regime-switching coefficient on the trend factor to avoid over-trading during high-volatility market transitions.

## Concrete changes from the parent
1. **Implemented a dual-source macro regime filter (USDRUB and Brent) using rolling volatility to modulate signal strength.** — Russian market liquidity and price action are heavily tied to commodity and FX regimes; conditioning the signal on these exogenous volatility spikes prevents over-trading during systemic shocks.
2. **Converted the aggressive volatility gate into a smoother inverse-linear liquidity weight.** — Replacing a power-gating function with a linear weight preserves more of the cross-sectional dispersion, improving universe coverage and reducing the turnover penalty induced by extreme filtering.

