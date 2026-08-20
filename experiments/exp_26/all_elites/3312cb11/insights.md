# Factor `3312cb11` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`51fed563`; explore=`a4bf7b6a`; inspirations=`cc92a648`, `0d532f54`

## Why this mutation
I am synthesizing a new microstructure mechanism by combining volume-price pressure with an Amihud liquidity-weighted trend, moving away from simple price slopes that are style-correlated. By incorporating macro-conditioning (USDRUB) and reducing the smoothing window, I aim to improve responsiveness to MOEX-specific regimes while lowering style correlation.

## Insights used
- Introduce exogenous macro-conditioning by multiplying the current slope factor by the recent trend of USDRUB or BRENT returns to account for local MOEX risk regimes.
- Introduce a non-linear interaction with dividend_yield to shift the factor away from canonical style clusters.
- The abnormal volume component (v / TS_SUM(v, 20)) captures intensity. Test an alternative: Amihud liquidity ratio, which better captures the price impact of trading volume in the MOEX environment.

## Concrete changes from the parent
1. **Constructed a microstructure-aware alpha using return-to-volume-impact (Amihud proxy) modulated by price-to-VWAP divergence.** — This replaces the simple price slope with a measure of liquidity-adjusted price pressure, which is less style-correlated while capturing the same information source (momentum) through a microstructure lens.
2. **Introduced USDRUB macro-conditioning as a multiplicative regime shift factor.** — MOEX is highly sensitive to FX risk. Conditioning alpha on the 60-day USDRUB trend aligns the factor with systemic risk regimes, improving robustness.
3. **Integrated dividend_yield as a non-linear cross-sectional anchor.** — By interacting the signal with dividend yield, we differentiate the factor from canonical growth/momentum clusters, reducing style_max_corr and broadening the library diversity.

