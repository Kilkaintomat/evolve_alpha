# Factor `96e27158` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f12b1ff4`; explore=`0ec27c92`; inspirations=`17174cdf`, `c685422c`

## Why this mutation
I am integrating a Corwin-Schultz microstructure spread component to capture liquidity risk premia and replacing the static 252-day volatility scaler with a more responsive 60-day window to improve regime adaptability. These changes directly address the high factor persistence and lack of microstructure sensitivity identified in the lineage, balancing the composite signal's component weights to improve RankICIR and reduce turnover costs.

## Insights used
- The factor relies heavily on slow EMA-based residual momentum. With factor_autocorr_raw at 0.997, it is too static. Introduce a faster signal component to improve responsiveness and reduce style_max_corr.
- Integrate microstructure information using the Amihud liquidity measure or the Corwin-Schultz spread (high/low price ratio) to capture liquidity-risk premia, which is currently underexplored in the composite signal.
- The vol_adjusted scaling uses a 252-day TS_STD. This is too slow for volatile markets. Switch to a 60-day window to allow the factor to adapt faster to regime shifts.

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz microstructure spread component as a structural alpha signal to capture liquidity risk premia.** — Microstructure signals like the price range ratio provide high-frequency information that is less correlated with slow momentum, effectively reducing the style_max_corr and improving cross-sectional ordering.
2. **Transitioned from a 252-day to a 60-day rolling window for historical volatility scaling.** — A 60-day window allows the factor to normalize its exposure more effectively during transient market regimes, reducing the impact of extreme volatility spikes on the cross-sectional ranking.
3. **Replaced the additive composite with a rank-normalized additive structure and a faster 5-bar DECAYLINEAR smoothing.** — Normalization via rank ensures that no single signal component dominates the distribution, while faster decay improves responsiveness to recent market shifts, addressing the high factor persistence.

