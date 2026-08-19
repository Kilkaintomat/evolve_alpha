# Factor `4b532bb3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`96233962`; explore=`24897946`; inspirations=`51d9f814`, `ee04f8aa`

## Why this mutation
This model addresses high turnover and style correlation by combining a volume-price divergence mechanism (VWAP-close pressure) with an overnight-intraday decomposition, conditioned by dividend yield to reduce crowding. By using a longer decay window and volume-weighting, the factor stabilizes its cross-sectional ordering while maintaining responsiveness to liquidity shocks.

## Insights used
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.
- Introduce a lead-lag interaction by multiplying the reversal signal by a lagged market beta or USDRUB trend to improve selection accuracy.
- Incorporate dividend yield as a conditioning filter; names with high trailing dividend yield often exhibit different reversal characteristics.

## Concrete changes from the parent
1. **Introduced volume-weighted price pressure (close/vwap) and overnight-intraday decomposition.** — Moving away from simple price-based ratios to volume-price interplay reduces correlation with crowded momentum factors and captures institutional execution frictions.
2. **Applied a 90-bar DECAYLINEAR smoothing filter and dividend yield conditioning.** — Increasing the decay window significantly reduces signal churn, lowering turnover regularizers, while dividend yield acts as a structural filter to isolate stable reversal regimes.

