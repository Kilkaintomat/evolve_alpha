# Factor `6e337585` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`773a55ab`; explore=`275ce19e`; inspirations=`17461277`, `96e27158`

## Why this mutation
I addressed the high turnover (205.0) by replacing the unstable linear component combination with a more stable, non-linear interaction between liquidity shocks and volume intensity. I also introduced a DECAYLINEAR smoothing at the final rank level to increase signal persistence and improve turnover, directly targeting the identified harmful turnover regularizer.

## Insights used
- turnover_optimization: High turnover (205.0) heavily penalizes fitness (regularizer 0.512). The factor_autocorr_raw (0.469) indicates excessive churning. Mutation should introduce a smoothing operator like DECAYLINEAR on the final ranking to increase signal persistence.
- mechanism_expansion: The factor relies on linear combinations of trend, liq_shock, and vol. Introduce non-linear interactions, such as cross-products of liquidity shocks and volume intensity, to capture microstructure anomalies better than simple linear sum.

## Concrete changes from the parent
1. **Implemented non-linear interaction between liquidity and volume intensity: `liq_shock * vol_conc`.** — Simple linear combinations often fail to capture conditional microstructure effects; multiplying liquidity shock by volume intensity helps isolate idiosyncratic shocks that are reinforced by volume, improving the signal's information quality.
2. **Applied DECAYLINEAR window smoothing to the final ranking factor.** — The previous high turnover was driven by raw signals fluctuating too rapidly; adding a decay-linear smoothing window directly increases signal autocorrelation and reduces the turnover penalty, which is critical for long-only book stability.

