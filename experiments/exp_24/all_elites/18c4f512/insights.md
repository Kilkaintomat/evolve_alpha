# Factor `18c4f512` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`92c429bc`; explore=`59a4b5ae`; inspirations=`791e5f0d`, `7095635a`

## Why this mutation
The current signal suffers from excessive turnover and noise amplification. I have introduced a structural shift towards a low-frequency, rank-stable signal by implementing a robust 252-day beta estimation for market-neutrality, replacing volatile tanh-based regime masks with a stable SMA trend-filter, and switching to a linear liquidity-diversity approach to ensure signal longevity.

## Insights used
- Factor turnover is excessive (signal_turnover_ann=49.4). The EMA(120) is insufficient to constrain churn.
- The liquidity filter uses a fixed 5.0 exponent in an exponential rank. This is too aggressive for the 50-stock cross-section.
- The final_signal uses Parkinson vol normalization. Since mdd (0.38) is high, the volatility scaling might be amplifying outlier price moves.

## Concrete changes from the parent
1. **Implemented a 252-day beta-neutralization window and replaced non-linear tanh regime filters with a robust 252-day SMA market trend filter.** — Longer estimation windows reduce the noise in beta-neutralization and market-trend filtering, which directly mitigates the high turnover and signal churn identified in previous iterations.
2. **Swapped exponential liquidity ranking for a linear rank-based diversity approach.** — Linear ranking maintains better cross-sectional diversity in a 50-security pool, preventing the signal from concentrating exclusively on the most liquid stocks and reducing the impact of high-turnover outliers.
3. **Replaced Parkinson volatility scaling with a simple 60-day realized volatility Z-score dampener.** — Parkinson range vol is prone to outlier noise; Z-scoring realized volatility provides a more robust normalization that stabilizes the signal during volatile regimes.

