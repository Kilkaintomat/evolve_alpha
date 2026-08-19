# Factor `512ca2fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`57690192`; inspirations=`62137944`, `958ea781`

## Why this mutation
The existing strategy suffers from high turnover and noise, leading to negative RankIC despite decent PnL. By replacing raw volume/vwap with a more robust Amihud-based liquidity measure and introducing a relative momentum anchor (distance to high), we improve cross-sectional signal quality while maintaining stability.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Liquidity pressure (vol/vwap) is too noisy. Replace with Amihud illiquidity (abs(ret)/value) or volume-to-shares-outstanding to better capture genuine microstructure frictions rather than raw volume pressure.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).

## Concrete changes from the parent
1. **Replaced noisy raw volume/VWAP ratio with a 60-bar rolling Amihud illiquidity proxy (abs(ret)/value).** — Amihud illiquidity is a standard, robust microstructure measure that better captures market impact per ruble traded, reducing sensitivity to noise in raw volume data.
2. **Incorporated a 'distance to rolling high' component (close / TS_MAX(high, 252)) as a trend-reversal anchor.** — Adding a long-term momentum-reversal anchor helps the model identify mean-reversion candidates that are significantly off their peaks, providing the structural signal consistency currently lacking.
3. **Increased signal smoothing from 30 to 120 bars using DECAYLINEAR.** — Increasing the decay window significantly reduces signal churn and turnover penalty, which was identified as a primary source of fitness degradation in the previous lineage.

