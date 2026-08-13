# Factor `ed530064` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`09d8d118`; explore=`3948bec5`; inspirations=`62a1979f`, `4a5feb5b`

## Why this mutation
I integrated a cross-sectional mean-reversion filter based on distance to the 252-day high to complement the existing trend signals, addressing the poor recent-period Martin ratio. I also improved signal stability and turnover by increasing final EMA smoothing and decoupling volatility horizons, as suggested by the identified insights.

## Insights used
- strategy_mutation: Combine current trend-momentum with a cross-sectional measure of 'distance to 252-day high'.
- strategy_mutation: Parkinson range captures intraday high/low variance effectively, but 60-day is too slow to react to regime shifts in volatility. Shorten to 20-day to improve responsiveness.
- parameter_tuning: Factor turnover (68.8) is relatively high despite autocorrelation 0.92. Increase EMA smoothing in the final step from EMA(5) to EMA(10) to reduce unnecessary execution costs.

## Concrete changes from the parent
1. **Incorporated a 'distance to 252-day high' anomaly into the signal synthesis.** — Adding a mean-reverting structural bias complements momentum by penalizing assets at extreme highs, improving performance robustness in the Russian market.
2. **Shortened the Parkinson volatility horizon from 60 to 20 bars and increased final signal smoothing from 5 to 10 bars.** — Shortening the volatility gate allows for faster adaptation to regime shifts, while increasing smoothing reduces undesirable execution churn.

