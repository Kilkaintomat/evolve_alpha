# Factor `32a78827` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`e89144fa`; inspirations=`511177cb`, `e1211560`

## Why this mutation
The new mechanism combines microstructure-based VWAP pressure with a volatility-dampened liquidity filter to address the high-turnover and inconsistency issues of the parent factors. By integrating a volatility-scaling component and a decay-weighted liquidity interaction, the signal is designed to prioritize high-conviction, stable regimes while reducing churn.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Current signal turnover (72.0) is too high, leading to excessive trading costs despite high RankAutocorr (0.929). Replace DECAYLINEAR(10) with a longer decay or an EMA(40) to reduce signal churn.

## Concrete changes from the parent
1. **Integrated a volatility-normalized VWAP pressure signal with liquidity filtering.** — Normalizing the VWAP pressure by rolling return volatility (TS_STD) dampens entries in unstable regimes, addressing high MDD; applying a 20-day decay filter reduces signal churn compared to high-frequency triggers.
2. **Added a macro-regime trigger by incorporating Brent crude price trends.** — Conditioning the directional bias on the sign of the recent macro-trend (Brent) adds a layer of regime-awareness, which helps robustness in market phases where commodity-linked stocks behave differently.

