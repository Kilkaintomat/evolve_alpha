# Factor `980d92c3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d1e10707`; explore=`bf6ef393`; inspirations=`7d7e9a87`, `59ea35d9`

## Why this mutation
The new mechanism combines volume-weighted momentum with price-volume pressure (close-to-vwap divergence) to create a more robust, liquidity-aware signal. By incorporating DECAYLINEAR smoothing and residualization against market returns, the factor addresses high churn and market-beta exposure while leveraging microstructure signals to improve predictive power.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_reinitialization][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a volume-weighted momentum signal combined with a VWAP-divergence factor to capture price-volume interplay.** — Moving away from simple price momentum to volume-validated trends reduces noise and improves information quality, as liquidity-validated moves are more persistent.
2. **Applied DECAYLINEAR smoothing and market-beta residualization to the primary factor.** — Smoothing reduces signal turnover (reducing the regularizer penalty), while residualizing against IMOEX removes market-beta noise, increasing the RankICIR.

