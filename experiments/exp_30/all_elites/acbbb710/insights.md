# Factor `acbbb710` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`48bc6f91`; explore=`9160d41e`; inspirations=`62137944`, `4a2f6605`

## Why this mutation
The current factor suffers from high turnover and sensitivity to microstructure noise, so I extended the EMA window to 120 bars to improve persistence and reduced the impact of noisy VWAP divergence by using a rank-based normalization. I also incorporated a 'distance to high' momentum anchor to improve the information decay horizon and cross-sectional RankIC as requested.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).

## Concrete changes from the parent
1. **Extended the EMA smoothing window for the signal from 40 to 120 bars to reduce turnover and increase signal persistence.** — High turnover metrics in previous generations suggest the signal is too reactive; a longer EMA window acts as a low-pass filter to capture more structural alpha while reducing trading costs.
2. **Incorporated a 'distance to rolling high' momentum anchor (close / TS_MAX(high, 252)).** — Adding a long-term momentum anchor helps stabilize the cross-sectional ranking and provides a complementary signal to the short-term microstructure pressure, improving the RankIC and reducing dependence on noisy daily returns.

