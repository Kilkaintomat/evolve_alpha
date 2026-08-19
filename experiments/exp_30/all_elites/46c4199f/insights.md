# Factor `46c4199f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`66b503d3`; explore=`9f51479c`; inspirations=`083fe757`, `891fe145`

## Why this mutation
I am combining microstructure-based reversal logic with a significantly longer smoothing window to stabilize turnover, addressing the identified 'high turnover' penalty. By incorporating a dynamic regime-switching bias using USDRUB volatility and using a normalized overnight gap measure, I expect to improve both the Martin recency ratio and the signal's information persistence.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- The overnight gap signal uses simple division. Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.
- Martin_recency is poor (-1.413), indicating inconsistent profit across time. Introduce a regime-switching bias using the RUONIA or USDRUB trend (e.g., multiply signal by SIGN(DELTA(ruonia, 20))) to adjust for macro sensitivity.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing window from 60 to 200 bars to reduce signal churn and transaction costs.** — High turnover (77.4) was significantly penalizing fitness; lengthening the decay window stabilizes the ranking and improves the net performance by reducing commissions.
2. **Replaced simple overnight gap with a volatility-normalized version: gap / TS_STD(gap, 20).** — Normalizing by volatility prevents noisy, low-liquidity overnight price jumps from disproportionately impacting the signal, leading to a more robust microstructure component.
3. **Introduced a macro regime-switching multiplier using USDRUB volatility, defined as SIGN(DELTA(USDRUB, 20)).** — This acts as a regime-switching bias to modulate signal strength according to macro sensitivity, which should help improve the consistency of returns across different market regimes (improving Martin recency).

