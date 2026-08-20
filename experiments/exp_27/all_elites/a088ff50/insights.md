# Factor `a088ff50` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b91aada`; explore=`4aeba9c9`; inspirations=`dd48bcef`, `fbbe88a5`

## Why this mutation
The current mechanism suffers from high turnover and noise amplification due to SIGNEDPOWER(..., 2.0). By replacing the exponent with a more stable squashing function (tanh) and incorporating a lag-based liquidity shock (Amihud) to replace the pure Parkinson filter, I am increasing robustness to noise and reducing turnover regularizer impact as suggested by the insights.

## Insights used
- strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is extremely short, leading to high turnover. Transition from daily-reactive to structural flow-based indicators to improve information decay.
- threshold_tuning][fragile][medium]: SIGNEDPOWER(x, 2.0) on raw signals often amplifies noise. Reduce the power exponent to 1.0 or use a non-linear squashing function like tanh to handle outliers better.
- strategy_mutation][fragile][high]: Noise filter (Parkinson volatility) is currently inverted (1/vol). Experiment with raw Parkinson dispersion levels, as high-vol regimes often require different alpha sign regimes.

## Concrete changes from the parent
1. **Replaced SIGNEDPOWER(..., 2.0) with a tanh normalization for signal squashing.** — Using a fixed power exponent of 2.0 on raw composites often leads to extreme outlier amplification and high turnover. Tanh provides a bounded, non-linear transformation that maintains rank order while reducing sensitivity to noise.
2. **Replaced the inverse Parkinson noise filter with a direct Amihud-inspired liquidity shock signal.** — Inverse volatility filters can be unstable in regime transitions. Using a direct liquidity proxy (Turnover / Absolute Return) provides a structural marker of cost-to-trade, which is more reliable for beta-neutral alpha.

