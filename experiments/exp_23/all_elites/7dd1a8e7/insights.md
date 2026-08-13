# Factor `7dd1a8e7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f145e0c5`; explore=`d19b26f9`; inspirations=`e6e8cf89`, `7d3c4c32`

## Why this mutation
I introduced a regime-aware volatility-of-volatility (vol-of-vol) measure to replace the static Parkinson range, capturing rapid regime shifts and improving recovery from drawdowns. I also replaced the rigid Amihud binary filter with a smooth, rank-based liquidity-risk penalty to reduce turnover while preserving universe coverage.

## Insights used
- [strategy_mutation]beneficialmedium: The Parkinson range volatility (120-day) is highly smoothed. Integrate a shorter-term 'volatility-of-volatility' measure to capture regime changes faster, improving the Martin ratio and recovery from drawdowns.
- [threshold_tuning]fragilemedium: The Amihud-based liquidity filter (Step 7) is too aggressive, contributing to turnover. Replace the hard liquid/illiquid binary filter with a smooth cross-sectional weight (e.g., sigmoid) to dampen rank volatility.
- [strategy_mutation]beneficialhigh: The factor relies heavily on Amihud liquidity and Parkinson range. While valid, it correlates strongly (0.896) with existing styles. Transition to cross-sectional lead-lag macro interactions to reduce style correlation.

## Concrete changes from the parent
1. **Replaced the binary Amihud liquidity filter with a soft, rank-based penalty.** — Binary filters create sharp discontinuities in the signal, leading to unnecessary rank volatility and turnover. A continuous penalty allows the model to scale conviction based on actual liquidity conditions without forcing names out of the signal.
2. **Integrated a 20-day 'volatility-of-volatility' measure (TS_STD of Parkinson range) to modulate signal sensitivity.** — Static volatility proxies are slow to adapt to regime shifts. By dynamically adjusting the signal weight based on the dispersion of intraday ranges, the model can automatically reduce risk during volatile periods.

