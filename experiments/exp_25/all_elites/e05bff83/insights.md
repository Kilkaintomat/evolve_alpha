# Factor `e05bff83` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2570b99c`; explore=`cb81f7a3`; inspirations=`72be62d8`, `39ca3e48`

## Why this mutation
I am preserving the successful microstructure interaction (VWAP pressure) and FX-beta loading while addressing the detrimental signal turnover and lack of persistence identified in the lineage. By increasing the smoothing window and incorporating a volume-based illiquidity penalty (Amihud-style), the signal becomes more robust and lower-churn.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (134.7) yields a large regularizer (0.337). Reduce turnover by increasing EMA smoothing window from 8 to 30+ to stabilize the signal and improve fitness.
- [feature_engineering][beneficial][medium]: FX-beta (REGBETA(60)) captures macro-sensitivity, but the raw price-to-VWAP ratio is noisy. Incorporate volume-based indicators like 'relative volume' or 'Amihud illiquidity' to better condition the microstructure signal.

## Concrete changes from the parent
1. **Increased smoothing duration for the factor composite and introduced volume-based conditioning.** — Increasing the DECAYLINEAR window from 60 to 90 bars and incorporating a relative turnover multiplier filters out high-frequency noise and creates a more persistent signal, reducing annual turnover costs and improving core fitness.
2. **Added an Amihud-inspired liquidity penalty to the VWAP pressure signal.** — Conditioning microstructure signals by liquidity helps isolate genuine price-liquidity mismatches from coincidental volatility in illiquid names, improving the robustness of the ranking.

