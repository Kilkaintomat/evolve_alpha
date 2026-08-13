# Factor `16974c35` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`c5f5d208`; inspirations=`7db99463`, `97bc74f0`

## Why this mutation
I am introducing a volatility-normalized microstructure component to augment the existing momentum/gap signal, addressing the inconsistency in performance (low Martin ratio) by balancing trend-following with mean reversion. The code incorporates an Amihud-based liquidity filter and Parkinson-range volatility regime adjustment to improve risk-adjusted consistency while preserving the core mechanism of previous high-performing lineages.

## Insights used
- strategy_mutation: High turnover (38.5) and factor_autocorr_raw (0.971) indicate the signal churns too much for its structure. Increase DECAYLINEAR windows from 20 to 60+ to enforce persistence and lower turnover costs.
- performance_analysis: Martin recency is -3.695, indicating poor consistency across recent half-year blocks. This suggests the factor's edge is unstable or regime-dependent. Diversify the signal by adding a mean-reverting microstructure component.
- strategy_mutation: Introduce a liquidity-risk factor using the Amihud proxy (abs(ret) / value). The current stability_mask (res_std) is useful, but direct microstructure penalty will improve risk-adjusted returns.

## Concrete changes from the parent
1. **Extended signal smoothing by increasing the DECAYLINEAR window from 20 to 90 days.** — Increasing the memory of the signal reduces high-frequency churn and stabilizes the factor against transitory market noise, directly lowering turnover costs and improving signal persistence.
2. **Integrated a liquidity-risk penalty derived from the Amihud proxy (abs(ret)/value).** — Penalizing illiquid assets directly helps mitigate microstructure noise and ensures the long-only book focuses on names where execution is stable, improving the risk-adjusted performance.
3. **Normalized the signal using a Parkinson-range volatility regime proxy.** — Scaling by intraday range dispersion (Parkinson) rather than simple return standard deviation provides a more nuanced volatility regime adjustment, helping to normalize signal strength across varying market environments.

