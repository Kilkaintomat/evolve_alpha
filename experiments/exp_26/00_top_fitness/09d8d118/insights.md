# Factor `09d8d118` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9dd86ecb`; explore=`9325500d`; inspirations=`97245536`, `3abe0cd2`

## Why this mutation
I am synthesizing the robust liquidity-gated momentum framework from the parent with a new intraday-overnight microstructure anomaly to improve consistency. This approach preserves the successful trend-reversion blending while addressing the Martin_recency deficiency by introducing a more dynamic regime modulation.

## Insights used
- [new_mechanism][beneficial][high]: The model lacks an overnight gap reversal signal. Incorporate a component that exploits the difference between open-to-close returns and overnight gaps to capture microstructure inefficiencies.
- [strategy_mutation][fragile][high]: The martin_recency (-0.553) suggests poor consistency across time blocks. Introduce a regime-dependent weighting using the USDRUB or brent trend to modulate signal intensity during market stress.
- [strategy_mutation][beneficial][medium]: The signal turnover (24.9) significantly penalizes fitness. Relax the 30-day EMA smoothing to reduce rank autocorrelation while maintaining the decay-linear trend logic.

## Concrete changes from the parent
1. **Integrated an overnight gap reversal component and modulated the signal synthesis with a USDRUB/Brent regime sensitivity measure.** — Adding an intraday-overnight spread component captures microstructure inefficiencies not present in simple trend signals. Regime modulation addresses consistency issues (Martin recency) by reducing signal weight during periods of high commodity/FX volatility.
2. **Adjusted final signal smoothing EMA window to 20 bars.** — Balancing signal responsiveness and turnover by relaxing the previous 30-bar EMA allows for faster adaptation to regime shifts, while still controlling churn compared to the original 5-10 bar windows.

