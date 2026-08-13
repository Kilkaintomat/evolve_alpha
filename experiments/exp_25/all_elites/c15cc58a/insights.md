# Factor `c15cc58a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b1dcc58a`; explore=`f4b2baf3`; inspirations=`3adc06e7`, `2570b99c`

## Why this mutation
The current alpha suffers from high turnover and noise due to short-term price-volume correlations. By shifting to a longer-horizon liquidity-adjusted microstructure signal (Amihud-style) and incorporating macro-trend conditioning, we stabilize the ranking and reduce trading costs while preserving sensitivity to regime shifts.

## Insights used
- Current signal relies on a 6-bar correlation of rank-transformed price range and volume
- Expand lookback windows to 20-60 bars to improve signal stability and reduce turnover
- Integrate liquidity-based metrics like Amihud or Corwin-Schultz spread estimates using high/low
- Factor autocorrelation (0.71) is too low for the provided turnover penalty

## Concrete changes from the parent
1. **Transitioned from high-churn 6-bar return-volume correlation to a smoother liquidity-and-microstructure-based signal (Amihud approximation).** — High churn directly penalizes fitness; by using a 60-bar lookback and a smoother rank-based liquidity metric, we ensure higher rank autocorrelation and lower turnover costs.
2. **Conditioned the core alpha signal with a long-term macro trend factor (USDRUB).** — Contextual conditioning adds robustness; indexing local alpha against macro trends helps neutralize non-alpha risk factors.

