# Factor `8ac842dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`628f8741`; explore=`0aadd7cf`; inspirations=`921a1e7b`, `14ac57e6`

## Why this mutation
This mutation preserves the robust price-volume momentum core while introducing a macro-conditioned tilt using USDRUB/Brent trends to improve signal stability, and replaces the rigid volatility adjustment with a smoother normalization to address the high signal turnover and poor beta-neutral performance.

## Insights used
- strategy_mutation[beneficial][medium]
- mechanism_design[beneficial][high]
- parameter_tuning[fragile][medium]

## Concrete changes from the parent
1. **Integrated a macro-factor conditional tilt using USDRUB and Brent return trends.** — Injecting macro-context (FX and Commodities) provides a structural alpha source independent of pure price-momentum, which helps diversify the signal and improves beta-neutral performance by filtering for macro-favorable regimes.
2. **Replaced the final tanh(ZSCORE(std_adj)) volatility dampener with a rolling Parkinson-volatility dampener.** — Shifting the volatility normalization to use range-based Parkinson volatility directly on inputs, rather than a late-stage tanh-ZSCORE adjustment, prevents signal distortion and better captures intraday tail risk variations.
3. **Reduced the regime_mask tanh multiplier from 2.0 to 1.0.** — Lowering the sensitivity of the regime mask reduces the frequency of extreme signal switches, which previously contributed to excessive signal churn and high turnover costs.

