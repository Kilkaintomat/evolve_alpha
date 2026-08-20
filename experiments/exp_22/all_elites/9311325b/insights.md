# Factor `9311325b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fefb0b8`; explore=`9f790892`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
This model integrates a liquidity-adjusted momentum mechanism with macro-conditioned (USDRUB) tilt to reduce style crowding while capturing regime-dependent persistence. It leverages the Corwin-Schultz spread proxy to penalize noisy/illiquid trends, addressing high style correlation and excessive turnover constraints identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism (SLOPE_T/close) is a high-correlation style clone. Mutation must shift from price-trend to liquidity/microstructure.
- [strategy_mutation][beneficial][medium]: Integrate microstructure measures: use Corwin-Schultz spread proxy.
- [strategy_mutation][beneficial][medium]: Incorporate macro-conditioned tilts: multiply the momentum slope by the sign of the 60-day USDRUB trend.

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted trend mechanism that uses Corwin-Schultz spread proxy as a penalty denominator.** — Penalizing price momentum signals by the bid-ask cost proxy (spread) filters out illiquid anomalies that suffer from high execution slippage, improving the model's robustness and reducing turnover.
2. **Implemented macro-regime conditioning via the 60-day USDRUB trend to directionally tilt the momentum factor.** — MOEX momentum performance is often conditional on FX regimes; anchoring the signal to the USDRUB trend helps capture latent factor persistence that static momentum models miss.

