# Factor `38f0e891` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`39c17fc3`; explore=`193db457`; inspirations=`2550512d`, `6b335e01`

## Why this mutation
I am combining the high-conviction microstructure signal (overnight gaps) with a more robust macro-regime interaction using USDRUB to improve signal sign-persistence. To address the turnover and consistency issues identified, I implemented a longer smoothing window and a median-based turnover dampener, ensuring higher signal stability and better cross-sectional ranking.

## Insights used
- Factor relies heavily on price momentum (style_max_corr=0.88), which is saturated; introduce micro-structure metrics like Corwin-Schultz spread or Amihud liquidity to differentiate from standard momentum clones.
- The overnight gap signal is a micro-structure component. Combine it with an intraday metric like (close-vwap)/vwap to capture price pressure/liquidity exhaustion instead of just gaps.
- Fitness (f1_net_pnl) is heavily penalized by turnover. Implement a 'slow' version by using a longer 60-bar TS_RANK to increase factor_autocorr_raw towards the 0.9 target.

## Concrete changes from the parent
1. **Replaced original momentum with a hybrid microstructure signal combining overnight gaps and VWAP pressure.** — Combining overnight information (gaps) with an intraday liquidity proxy (VWAP pressure) provides a more diversified signal than price momentum alone, reducing reliance on saturated strategies.
2. **Introduced a regime-conditioned decay using USDRUB volatility to modulate signal intensity.** — Conditioning on macro volatility filters noise during unstable regimes, improving the consistency of the signal across different market environments.
3. **Increased signal smoothing and normalization to 60-day windows and TS_RANK.** — Extending the lookback and using cross-sectional ranking significantly reduces signal turnover (churn) and aligns the factor autocorrelation closer to the desired 0.9 targets for stable beta-neutral book performance.

