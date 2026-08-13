# Factor `779b0629` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573b613d`; explore=`4e42a2b0`; inspirations=`bae4adfc`, `bb7e2cd9`

## Why this mutation
The current signal suffers from high turnover and churn despite good information content (IC). I am introducing a volatility-scaled decay mechanism and a more robust liquidity filter to dampen signal noise and improve the signal-to-noise ratio in line with the identified insights.

## Insights used
- [turnover_optimization]
- [volatility_gate]
- [liquidity_gate]

## Concrete changes from the parent
1. **Implemented volatility-scaled signal smoothing using Parkinson volatility as the scaling factor.** — Parkinson volatility is a more robust proxy for intraday stress than standard deviation and helps dampen signal strength during high-volatility regimes, reducing unnecessary trades.
2. **Strengthened liquidity gating by combining Amihud-based filtering with volume-weighted thresholds.** — The previous liquidity gate allowed too many noisy, illiquid trades; combining Amihud with volume metrics stabilizes the universe and reduces signal churn.

