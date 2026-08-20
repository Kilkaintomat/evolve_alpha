# Factor `c3c07f08` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`8d378185`; explore=`90e9050d`; inspirations=`b835550b`, `e6a2a78b`

## Why this mutation
This model addresses high signal turnover by replacing simple return-based indicators with microstructure-aware liquidity factors and introduces a regime-dependent macro interaction. By combining the Corwin-Schultz spread proxy with volatility-scaled momentum, the model targets both microstructure frictions and broader price trends while maintaining robustness through ZSCORE normalization.

## Insights used
- [turnover_regularization][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]

## Concrete changes from the parent
1. **Implemented Corwin-Schultz microstructure spread proxy to capture liquidity-friction-driven reversals, replacing simple return-based momentum.** — Microstructure proxies identify stocks likely to undergo short-term reversals due to liquidity provider behavior, offering a more robust structural edge than raw price momentum and reducing reliance on volatile turnover metrics.
2. **Refined the macro-conditioning interaction by using ZSCORE-normalized FX trend strength instead of a binary sign trend.** — Normalization prevents extreme macro-regime shifts from overpowering the stock-selection ranking, ensuring the system remains sensitive to trend intensity while improving cross-sectional stability.
3. **Increased the DECAYLINEAR smoothing window to 25 to reduce raw turnover and associated penalties.** — Higher smoothing reduces signal churn in the presence of noise, directly addressing the turnover regularizer penalty observed in previous iterations while maintaining a medium-term information horizon.

