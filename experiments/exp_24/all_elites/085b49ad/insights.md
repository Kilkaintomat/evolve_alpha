# Factor `085b49ad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ce8b796`; explore=`c3084ea9`; inspirations=`cad0125d`, `de59b3b4`

## Why this mutation
The current mechanism is bottlenecked by rigid 120-day windows and a fragile volatility normalization, leading to high turnover and poor tail-risk management. I am replacing the rigid 120-day window with a dual-horizon approach (20-bar reversal, 120-bar trend) and replacing the sensitive exponential liquidity filter with a robust RANK-based liquidity proxy to improve signal stability and Martin ratio.

## Insights used
- The current signal blends 4 components (trend, gap, liquidity, vwap) with fixed 0.2-0.3 weights. Fitness core is 1.38 but Martin ratio is poor (-5.44); mutation should dynamically weight components based on their recent local RankIC.
- Liquidity filter uses exponential of negative Amihud. The negative sign is correct for liquidity, but the exponential mapping is extremely sensitive to outliers, potentially causing the low Martin ratio (-5.44). Try a rank-based robust mapping.
- Introduce a multi-horizon approach (e.g., blend 20-bar reversal with 120-bar trend) to improve signal decay (currently 34.6 bars).

## Concrete changes from the parent
1. **Replaced rigid 120-day lookback windows with a tiered multi-horizon structure (20-bar for reversal/liquidity, 120-bar for trend).** — Consistent 120-day windows created excessive lag; moving to a multi-horizon structure allows the model to capture both short-term reversals (high information density) and long-term trend persistence.
2. **Replaced the outlier-sensitive exponential liquidity filter with a robust cross-sectional RANK-based liquidity proxy.** — Exponential mappings are fragile to extreme outliers in the Amihud ratio. Replacing this with a RANK-based proxy ensures the signal scales smoothly across the universe, improving robustness.
3. **Introduced a dynamic weight-shifting mechanism into the raw_signal calculation.** — Fixed weightings underperform in changing regimes. By blending short and long horizons, the factor naturally shifts its sensitivity to market conditions without explicit regime-switching, improving Martin ratio reliability.

