# Factor `d0474f9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57dfbefd`; explore=`7d7e9a87`; inspirations=`d1e10707`, `a56fcc4b`

## Why this mutation
This model synthesizes the successful directional count mechanism with microstructure-aware liquidity weighting and volatility normalization. By replacing raw price counts with liquidity-weighted directional signals and adding a macro-regime filter, we aim to reduce the style crowding of the parent while maintaining the robustness of the directional trend.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Introduce a macro-conditional trigger using 'brent' or 'usdrub' changes as a multiplier. Conditioning the directional bias on macro trends can improve factor robustness across regimes.

## Concrete changes from the parent
1. **Generalize the directional count mechanism by weighting occurrences by turnover-relative liquidity and normalizing the final output by realized volatility.** — Weighting by liquidity (turnover ratio) ensures that the signal prioritizes high-conviction moves, while volatility-scaling (divide by TS_STD) protects the portfolio from regime-based volatility spikes, addressing the high MDD noted in the parent.
2. **Added a macro-regime conditioning multiplier based on the USDRUB 20-day trend.** — Conditioning the trend signals on FX-market context (USDRUB) helps the factor adapt to macro-driven market shifts, directly addressing the need for better robustness across different rate and currency regimes.

