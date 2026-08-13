# Factor `e7d705f7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`329ccc1c`; explore=`cc5d9ff1`; inspirations=`24e7aa19`, `e647b158`

## Why this mutation
The system retains the core market-neutral microstructure mechanism while introducing a volatility-scaling term to the liquidity shock to reduce regime-specific noise and improving rank stability. This targets the identified Martin ratio fragility and high turnover metrics observed in the recent lineage.

## Insights used
- The signal turnover (36.9) is too high for a 'slow' ranking goal, causing a significant fitness drag (turnover_reg: 0.092). Increase the EMA smoothing window from 90 to 180-250 to reduce churn.
- Martin_recency is low (-0.779), indicating inconsistent performance across epochs. Introduce a time-series volatility normalization (e.g., divide by TS_STD(scaled_signal, 60)) to dampen regime-specific noise.
- The current signal uses a linear interaction (neutral_signal * raw_liquidity), which may overemphasize outliers. Use SIGNEDPOWER or LOG to dampen extreme liquidity-impact values and improve RICIR.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 60 to 200 bars to enforce a more persistent, low-churn ranking.** — Reducing signal turnover is essential for managing execution costs and improving overall fitness, as observed in the lineage where high turnover consistently penalizes net PnL.
2. **Normalized the microstructure signal by 60-day trailing volatility and used SIGNEDPOWER to dampen outlier sensitivity.** — This addresses the low Martin ratio by making the signal more robust to regime-shift volatility, reducing the impact of liquidity-shock spikes during high-volatility market events.

