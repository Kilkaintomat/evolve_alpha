# Factor `add72ed2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8935bbd7`; explore=`df0306e1`; inspirations=`d000a747`, `962a7851`

## Why this mutation
The factor incorporates a regime-dependent gap persistence filter (TS_CORR) and a macro-trend interaction (USDRUB) to reduce style crowding, while harmonizing inputs to RANK to avoid cross-sectional outlier dominance. EMA smoothing is tightened to 4 bars to balance responsiveness with turnover reduction, directly addressing the high-turnover failure mode observed in recent generations.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.967) indicates an overly slow ranking, causing high turnover (50.0). Reduce EMA smoothing window from 10 to 3-5 to increase responsiveness and reduce lag.
- [mechanism_discovery][beneficial][high]: Overnight gap is a strong signaller. Introduce a 'gap persistence' metric using TS_CORR(gap, mkt_ret, 20) to condition the gap signal on market regime.
- [mechanism_discovery][beneficial][medium]: Introduce a macro-tilt: multiply the composite signal by the recent 22-day trend of USDRUB (or BRENT) to capture macro-regime dependency in the cross-section.

## Concrete changes from the parent
1. **Implemented a regime-conditioned signal interaction where the overnight gap is filtered by its rolling correlation with market returns.** — Conditioning the gap signal on market regime (TS_CORR) filters out noise and ensures the alpha is robust to broader market movements, improving signal quality.
2. **Added a macro-regime tilt by interacting the composite signal with the 22-day slope of the USDRUB exchange rate.** — Macro-interaction helps capture structural regime shifts in the MOEX market, reducing reliance on pure price momentum and improving style diversification.
3. **Harmonized all composite components into a unified RANK space and tightened the output EMA smoothing window to 4 bars.** — This reduces cross-sectional outlier sensitivity while increasing signal responsiveness, aiming to lower the turnover regularizer penalty through faster, more stable ranking.

