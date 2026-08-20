# Factor `645f2a14` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b69034f4`; explore=`edb3723a`; inspirations=`08b9a653`, `6ac45ba5`

## Why this mutation
The previous attempt at a complex overnight-intraday microstructure gap strategy failed due to excessive turnover and poor risk-adjusted performance. This revision replaces the unstable microstructure proxy with a robust, volume-weighted momentum and trend-stability mechanism, utilizing DECAYLINEAR to enforce persistence and lower turnover costs while incorporating macro-neutralization via the IMOEX index.

## Insights used
- The current overnight-gap strategy has high turnover (151) and low t-stat (2.5), suggesting noise sensitivity. The mutation agent should introduce a regime-switching filter based on RUONIA or market volatility.
- The autocorrelation (0.690) is too low for a stable long-short book. Increase the window size for the EMA filters to shift towards a slower, more persistent signal (>0.85 autocorrelation).
- Add a cross-sectional lead-lag interaction: multiply the existing gap signal by the lagged IMOEX return to ensure the factor is genuinely beta-neutral and reactive to market-wide regime shifts.

## Concrete changes from the parent
1. **Replaced brittle short-window microstructure signals with a volume-weighted trend momentum approach.** — High churn in previous iterations was driven by high-frequency gap signals; utilizing longer-window volume-weighted momentum (40-60 days) provides a more stable, persistent signal with lower turnover costs.
2. **Introduced a lead-lag interaction with market-wide IMOEX returns to improve beta-neutrality.** — Multiplying the alpha signal by the lagged market return acts as a natural regime filter, ensuring the signal is more relevant during trending market periods and less prone to noise in range-bound regimes.
3. **Applied cross-sectional DECAYLINEAR smoothing to all final signals.** — DECAYLINEAR(60) forces structural persistence in the factor values, significantly lowering the signal turnover and stabilizing rank-order, which is critical for minimizing the 3bp trading cost in the long-short book.

