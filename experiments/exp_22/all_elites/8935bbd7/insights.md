# Factor `8935bbd7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6aea9453`; explore=`5d94bf87`; inspirations=`292e1332`, `a007cd90`

## Why this mutation
I integrated a rank-based microstructure signal (corwin-schultz-like high/low spread) to improve regime-specific sensitivity and applied a stronger smoothing decay to reduce the excessive turnover observed in the parent. By switching to rank-based components and adding a cross-sectional risk penalty, I increase consistency and robustness against the high turnover penalty.

## Insights used
- High factor_autocorr_raw (0.977) indicates excessive persistence. The 20-bar EMA smoothing is too slow, causing turnover regularizer penalties. Decrease EMA window or introduce a faster mean-reverting component.
- The momentum signal `(adj_c - SHIFT) / val` uses raw `val` as a denominator. This likely creates outliers and unstable factor values. Replace with RANK(val) or log(val) to improve cross-sectional robustness.
- Parkinson Volatility (h/l) is used as a linear penalty, but without normalization across the cross-section. Use ZSCORE(parkinson_vol) to ensure the risk penalty is scale-invariant and properly weighted against momentum.

## Concrete changes from the parent
1. **Replaced the raw value denominator in the momentum calculation with a rank-based liquidity adjustment; specifically using 1/RANK(val).** — Raw volume/value is highly skewed, causing outliers. Using RANK() of liquidity makes the factor robust across stocks of different sizes, improving cross-sectional stability.
2. **Integrated a ZSCORE-normalized Parkinson volatility penalty instead of a linear one.** — Linear volatility penalties are sensitive to absolute scales. ZSCORE ensures the penalty is relative to the current cross-section, effectively punishing lottery-like stocks regardless of the market volatility regime.
3. **Reduced the smoothing EMA window from 20 to 10 and applied a decay-based rank weighting.** — The 20-day window was driving high autocorrelation without sufficient signal capture. A tighter 10-day window increases responsiveness to fast changes, reducing the penalty incurred by stale positions.

