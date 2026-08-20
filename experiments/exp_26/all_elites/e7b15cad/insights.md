# Factor `e7b15cad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`76236a91`; inspirations=`0e39c4f6`, `92e952aa`

## Why this mutation
The current mechanism is bottlenecked by excessive smoothing and an overly static regime gate, which limits the recency ICIR. By combining a faster EMA(40) to improve signal recency with a dynamic trend-following regime filter based on IMOEX, we aim to improve both the information horizon and performance during regime shifts.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- [strategy_mutation][fragile][high]: The negative martin_recency (-0.499) indicates inconsistent performance across time blocks; replace regime_gate_macro with a momentum-based regime filter (e.g., trend of IMOEX) to ensure stability during market shifts.

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 80 to 40 bars to increase signal sensitivity to recent return regimes.** — High autocorrelation and turnover metrics suggested excessive lag. A 40-bar horizon balances responsiveness with the need for turnover control, aiming to improve recency-weighted metrics.
2. **Replaced USDRUB/RUONIA macro regime filters with a momentum-based IMOEX trend indicator.** — Existing macro filters were brittle and contributed to negative martin_recency. An IMOEX-based filter aligns the regime guard with the market context of the fitness metric, ensuring better stability during broad market shifts.

