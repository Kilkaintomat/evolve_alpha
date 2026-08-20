# Factor `1d7473c6` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`c378ab0c`; explore=`e187b784`; inspirations=`c3c2984d`, `e05bff83`

## Why this mutation
The signal currently suffers from excessive turnover and noise, dragging down the fitness metric. By replacing the noisy short-term market interaction with a stable, longer-term trend and applying heavier smoothing, we align the mechanism with the long-only book requirements, aiming to satisfy the autocorrelation gate and reduce turnover costs.

## Insights used
- [strategy_mutation][harmful][high]: Current turnover (76.1) is prohibitively high, dragging down fitness. Increase DECAYLINEAR windows or average them to reach rank_autocorr > 0.9, targeting a signal turnover below 10.
- [policy_bias_optimization][fragile][medium]: The market-interaction term (lagged_mkt) uses a 3-day mean which is noisy. Replace this with a longer-term trend sign or a macro regime filter (e.g., USDRUB trend) to improve signal stability.
- [strategy_mutation][harmful][medium]: The dual-smoothing (0.3/0.7) puts too much weight on the fast signal. Shift weights to 0.1/0.9 to align with the required autocorrelation gate for lower turnover.

## Concrete changes from the parent
1. **Adjusted the signal smoothing weights to favor persistence; specifically shifted from a 0.3/0.7 fast/slow mix to a 0.1/0.9 weighting for the DECAYLINEAR components.** — Increasing the weight of the slower signal component forces higher rank autocorrelation, effectively reducing turnover costs and stabilizing the long-only book strategy.
2. **Replaced the noisy 3-bar rolling market interaction with a more persistent macro-regime indicator; specifically used a 126-bar EMA trend of market returns to sign the alpha.** — Replacing a short-term, reactive interaction with a structural market-regime filter reduces signal flipping, improving the robustness of the factor over long-term holding periods.

