# Factor `a3a1044b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8c375afa`; explore=`70727224`; inspirations=`598c0f6a`, `cd6c843f`

## Why this mutation
This factor combines volume-price interplay (VWAP pressure) with macro-conditioning (USDRUB correlation) and decay-based smoothing. By replacing the unstable exponentiation and the high-churn momentum signal with a volatility-normalized, macro-sensitive microstructure factor, we address the turnover and correlation-crowding issues identified in both parents.

## Insights used
- [mechanism_shift][beneficial][high]: The current factor mimics momentum/trend styles (style_max_corr 0.825). To reduce crowding and improve fitness, incorporate volume-price interaction data (e.g., VWAP pressure or turnover-conditioned reversal) to capture non-momentum risk premia.
- [strategy_mutation][fragile][medium]: Current turnover (36.7) is excessive for a 20-day trend signal. Introduce a decay function (DECAYLINEAR) on the SLOPE_T output to dampen rapid rank flips and stabilize the long-short portfolio turnover.
- [strategy_mutation][harmful][high]: The exponentiation in (t1 ** t2) is highly unstable and causes extreme rank volatility. The signal turnover is excessive at 197.2, penalizing fitness. Replace exponentiation with a linear combination or rank-based weighting.

## Concrete changes from the parent
1. **Incorporated volume-price divergence signal using VWAP and close price, normalized by volatility.** — VWAP divergence captures intraday liquidity pressure which is a more stable alpha source than raw price slopes. Normalizing by volatility (TS_STD) ensures the signal remains robust across varying market regimes.
2. **Introduced DECAYLINEAR smoothing on the final cross-sectional result.** — High turnover is a recurring failure mode. Smoothing the signal with DECAYLINEAR (window 20) significantly reduces rank churn, lowering the turnover regularizer penalty without sacrificing informational content.
3. **Added USDRUB macro-conditioning to the signal.** — Macro context helps filter signal directionality, which is crucial for beta-neutral books. Multiplying by the FX trend allows the factor to adapt its exposure to liquidity regimes linked to the currency market.

